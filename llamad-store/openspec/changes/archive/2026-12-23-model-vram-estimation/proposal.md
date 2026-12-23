# Proposal

## Why

In the Models catalog, the existing `Size` column only shows on-disk weight file size (`sizeBytes`), which understates actual GPU memory needed at runtime because it omits KV cache and CUDA/runtime overhead. Operators planning multi-GPU deployments need an approximate VRAM estimate directly in the model list so they can judge whether a model fits their cluster's available VRAM before configuring a deployment.

## What Changes

- Parse GGUF binary header metadata (`<arch>.block_count`, `<arch>.attention.head_count`, `<arch>.attention.head_count_kv`, `<arch>.embedding_length`, `<arch>.attention.key_length`, `<arch>.attention.value_length`, `general.file_type`) during `ModelCatalog.scan()` in `llamad-server` for both standalone `.gguf` files and Ollama `sha256-*` blobs (pure Python `struct`, zero new external dependencies).
- Compute an approximate total VRAM estimate (`Total VRAM ≈ Model Weights + KV Cache + Compute / Runtime Overhead`) using the portal's default deployment baseline (`8192` context tokens, `q8_0` KV cache quantization) when GGUF attention metadata is available, with a weight-based heuristic fallback when a file is not a standard GGUF or lacks attention keys (e.g., hybrid SSM models).
- Use GGUF `general.file_type` as a fallback to populate `quantization` when the model name/filename does not contain a quantization token.
- Extend the `Model` schema in `contracts/openapi.yaml`, `llamad-server`, and `llamad-portal` with `estimatedVramBytes` and a structured `vramEstimate` breakdown (`weightsBytes`, `kvCacheBytes`, `overheadBytes`, `contextSize`, `kvCacheType`, `method`: `"gguf"` or `"heuristic"`).
- Add an **Est. VRAM** column (displayed in GB) to the `ModelsView` table in `llamad-portal`, including a tooltip showing the `Weights + KV Cache + Overhead` breakdown and estimation method.

## Capabilities

### New Capabilities

### Modified Capabilities
- `cluster-rest-api`: Extend the `Model` resource returned by `GET /api/v1/models` and `POST /api/v1/models/scan` with GGUF-derived (or heuristic fallback) VRAM estimation fields (`estimatedVramBytes` and `vramEstimate`) and GGUF `file_type` quantization fallback.
- `cluster-web-portal`: Display the approximate runtime VRAM requirement in GB as a new column in the Models catalog table alongside on-disk file size, with a breakdown tooltip.

## Impact

- **Contract & Specs (`llamad-store`)**: `contracts/openapi.yaml` (`Model` schema and new `ModelVramEstimate` schema), delta specs for `cluster-rest-api` and `cluster-web-portal`.
- **Backend (`llamad-server`)**: New pure-Python GGUF header parser module, updated `ModelCatalog` in `src/llamad/coordinator/models_scan.py`, updated Pydantic `Model` schema in `src/llamad/schemas/models.py`, and unit tests in `tests/test_models_scan.py` and `tests/test_schemas.py`.
- **Frontend (`llamad-portal`)**: Updated `Model` TypeScript interface in `src/api/types.ts`, new `Est. VRAM` column with breakdown tooltip in `src/views/ModelsView.tsx`, and updated frontend tests in `src/App.test.tsx`.
- **Dependencies**: None (uses Python standard library `struct` only).
