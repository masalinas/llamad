# Spec Delta

## MODIFIED Requirements

### Requirement: Local LLM model catalog discovery
The coordinator backend SHALL expose `/api/v1/models` endpoints to list and rescan local LLM models, resolving Ollama manifests to their underlying `sha256-*` blob paths alongside standalone `.gguf` files, and computing an approximate runtime VRAM estimate for each model using GGUF header metadata with a weight-based heuristic fallback.

#### Scenario: List discovered models
- **WHEN** the frontend sends `GET /api/v1/models`
- **THEN** the backend returns HTTP 200 with a JSON array of models containing `id`, `name`, `source` (`ollama` or `gguf`), `path`, `sizeBytes`, `quantization`, `estimatedVramBytes`, and `vramEstimate` (`weightsBytes`, `kvCacheBytes`, `overheadBytes`, `contextSize`, `kvCacheType`, `method`)

#### Scenario: Trigger model catalog rescan
- **WHEN** the frontend sends `POST /api/v1/models/scan`
- **THEN** the backend rescans configured Ollama and GGUF directories, recomputes each model's VRAM estimate, and returns HTTP 200 with the refreshed model list

#### Scenario: Compute GGUF-based VRAM estimate and quantization fallback
- **WHEN** a discovered `.gguf` file or Ollama `sha256-*` blob contains a valid GGUF header with Transformer attention metadata (`block_count`, `attention.head_count`, `attention.head_count_kv`, and `head_dim` via `attention.key_length` or `embedding_length / attention.head_count`)
- **THEN** the backend calculates `vramEstimate.kvCacheBytes` for the `8192` context / `q8_0` KV baseline, adds model weights and runtime overhead to produce `estimatedVramBytes`, sets `vramEstimate.method` to `"gguf"`, and uses `general.file_type` to populate `quantization` when the model name does not specify one

#### Scenario: Fall back to weight-based heuristic when GGUF metadata is unavailable
- **WHEN** a discovered model file is not a valid GGUF binary or lacks required attention metadata keys
- **THEN** the backend computes `estimatedVramBytes` using a weight-based heuristic (`weightsBytes + heuristicKvBytes + overheadBytes`) and sets `vramEstimate.method` to `"heuristic"` without failing the scan
