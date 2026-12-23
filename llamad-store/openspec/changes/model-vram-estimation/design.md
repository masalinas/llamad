# Design

## Context

See `proposal.md` for motivation and scope.

Currently, `ModelCatalog` in `llamad-server/src/llamad/coordinator/models_scan.py` discovers Ollama blobs and `.gguf` files using only filesystem metadata and Ollama manifest JSON (`sizeBytes`), and guesses `quantization` from the model name regex. Both `.gguf` files and Ollama `application/vnd.ollama.image.model` blobs are standard GGUF v2/v3 binaries whose first few kilobytes contain model architecture metadata.

`llamad-server` has no third-party GGUF dependency and `contracts/openapi.yaml` enforces `additionalProperties: false` on `Model`.

## Goals / Non-Goals

**Goals:**
- Accurately estimate runtime VRAM (`Weights + KV Cache + Compute / Runtime Overhead`) for Transformer models by reading GGUF binary headers directly during model catalog scan.
- Keep `llamad-server` dependency-free for GGUF parsing (pure Python `struct`, reading only the header key-value section).
- Always return a valid, non-negative VRAM estimate even for non-GGUF, truncated, or hybrid-architecture (e.g., SSM/Mamba) files via a deterministic heuristic fallback.
- Expose both the total `estimatedVramBytes` and its structured `vramEstimate` breakdown over `/api/v1/models` so `llamad-portal` can display `Est. VRAM` in GB with an informative hover tooltip.
- Improve `quantization` detection using GGUF `general.file_type` when the filename regex finds no match.

**Non-Goals:**
- Live interactive context-length recalculation in `ModelsView` or `NewDeploymentModal` (can be added later using the same metadata).
- Exact per-GPU or per-RPC-node VRAM splitting simulation (depends on runtime `-ts`, `-sm`, and `-ngl` choices).
- Parsing tensor tables or loading model weights into memory.

## Decisions

### 1. Pure-Python GGUF v2/v3 header reader (`llamad.coordinator.gguf_meta`)
- **Decision**: Implement a small, self-contained GGUF v2/v3 header parser in `llamad-server/src/llamad/coordinator/gguf_meta.py` using Python's `struct` module. It reads magic (`GGUF`), version (`2` or `3`), `tensor_count`, `metadata_kv_count`, and iterates through key-value pairs—extracting only scalar keys of interest (`general.architecture`, `general.file_type`, `<arch>.block_count`, `<arch>.attention.head_count`, `<arch>.attention.head_count_kv`, `<arch>.embedding_length`, `<arch>.attention.key_length`, `<arch>.attention.value_length`) while skipping large arrays (such as tokenizer vocabularies) via bounded seeks/reads.
- **Rationale**: Zero external dependencies, sub-millisecond per file (reads only header bytes, never tensor data), and handles both standalone `.gguf` files and Ollama `sha256-*` blobs identically.
- **Alternative considered**: Adding the `gguf` PyPI package. Rejected to avoid pulling `numpy`/heavy transitive dependencies solely to read ~6 scalar header integers.

### 2. VRAM estimation formula and default baseline
- **Decision**: Use the portal's default deployment settings (`contextSize = 8192`, `kvCacheType = "q8_0"`, `bytes_per_elem = 1.0625` for `q8_0` — 34 bytes per 32-element block) as the baseline:
  - `weightsBytes = sizeBytes`
  - **GGUF path (`method = "gguf"`)**:
    - `n_layers = <arch>.block_count`
    - `n_heads = <arch>.attention.head_count`
    - `n_kv_heads = <arch>.attention.head_count_kv` (defaults to `n_heads` if omitted, i.e., MHA)
    - `head_dim_k = <arch>.attention.key_length` or `embedding_length // n_heads`
    - `head_dim_v = <arch>.attention.value_length` or `head_dim_k`
    - `kvCacheBytes = int(n_layers * n_kv_heads * (head_dim_k + head_dim_v) * contextSize * 1.0625)`
    - `overheadBytes = int(1024 ** 3 + 0.05 * weightsBytes)` (1 GiB CUDA context + compute graph baseline + 5% runtime buffer)
  - **Heuristic fallback (`method = "heuristic"`)**:
    - Triggered if the file is unreadable, lacks `GGUF` magic, uses an unsupported version, or omits `block_count` / `head_count` / `embedding_length`.
    - `kvCacheBytes = int(0.10 * weightsBytes)`
    - `overheadBytes = int(1024 ** 3 + 0.05 * weightsBytes)`
  - `estimatedVramBytes = weightsBytes + kvCacheBytes + overheadBytes`
- **Rationale**: Separately handling `key_length` and `value_length` supports architectures like DeepSeek MLA / Gemma 2 where K and V head dimensions may differ from `embedding_length / n_heads`. Matching the `8192` + `q8_0` defaults in `NewDeploymentModal` keeps the catalog estimate consistent with a default deployment.
- **Alternative considered**: Weight-only heuristic everywhere (`weights * 1.15 + 1 GB`). Rejected because GQA vs MHA models of identical disk size can differ by >5x in KV cache size.

### 3. OpenAPI and Pydantic schema shape
- **Decision**: Add `estimatedVramBytes: int` and `vramEstimate: ModelVramEstimate` (`weightsBytes`, `kvCacheBytes`, `overheadBytes`, `contextSize`, `kvCacheType`, `method: "gguf" | "heuristic"`) to `Model` in `contracts/openapi.yaml`, `llamad-server/src/llamad/schemas/models.py`, and `llamad-portal/src/api/types.ts`.
- **Rationale**: `estimatedVramBytes` makes simple table rendering trivial while `vramEstimate` gives the UI tooltip exact component numbers without duplicating formula constants in TypeScript.

### 4. Quantization fallback from `general.file_type`
- **Decision**: Keep `_detect_quantization(name)` as the primary source and fall back to mapping GGUF `general.file_type` enum integers (e.g., `2 -> Q4_0`, `7 -> Q8_0`, `15 -> Q4_K_M`, `17 -> Q5_K_M`, `18 -> Q6_K`, etc.) when the name regex returns `None`.
- **Rationale**: Ollama tags like `qwen3.6:27b` or `nemotron-3.5-lightning:latest` often omit quantization from the tag name; reading `general.file_type` fills the `Quantization` column accurately at zero extra I/O cost.

### 5. UI presentation in `ModelsView`
- **Decision**: Add an `Est. VRAM` column right after `Size` in `llamad-portal/src/views/ModelsView.tsx`, formatted with the existing `formatSizeGb` helper (`~XX.XX GB`), with a native `title` tooltip displaying:
  `Weights: X.XX GB + KV Cache (8192, q8_0): Y.YY GB + Overhead: Z.ZZ GB (GGUF metadata | heuristic)`
- **Rationale**: Keeps the table compact and scannable while explaining the difference between `Size` and `Est. VRAM` on hover.

## Risks / Trade-offs

- [Hybrid/SSM architectures (e.g., Mamba, Nemotron-H) have fewer attention layers than `block_count`] → The GGUF estimate may slightly overestimate KV cache for hybrid models, which is safe (conservative) for VRAM planning; if attention keys are absent, it cleanly falls back to `"heuristic"`.
- [Large tokenizer arrays in GGUF headers could slow scanning if parsed eagerly] → Skip array values by advancing the file cursor without decoding strings when the key is not in the small allowlist of needed metadata keys, and cap maximum metadata entries/bytes read per file.
- [Actual runtime VRAM still varies with `-c`, `-ctk`/`-ctv`, `-ngl`, and multi-GPU RPC buffers] → Label the column `Est. VRAM` with a `~` prefix and include the `8192 / q8_0` baseline in the tooltip so expectations are explicit.
