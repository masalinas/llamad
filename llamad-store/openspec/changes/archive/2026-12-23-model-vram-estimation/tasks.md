# Tasks

## 1. OpenAPI Contract & Shared Schemas

- [x] 1.1 Update `llamad-store/contracts/openapi.yaml` to add `ModelVramEstimate` (`weightsBytes`, `kvCacheBytes`, `overheadBytes`, `contextSize`, `kvCacheType`, `method`) and add required `estimatedVramBytes` and `vramEstimate` properties to `Model`; verify YAML parses cleanly and schema matches `cluster-rest-api` delta spec.
- [x] 1.2 Update `llamad-server/src/llamad/schemas/models.py` (and `schemas/__init__.py` exports if needed) to define `ModelVramEstimate` and add `estimatedVramBytes` and `vramEstimate` to `Model`, updating `llamad-server/tests/test_schemas.py`; verify with `uv run pytest tests/test_schemas.py -q`.

## 2. GGUF Header Metadata Parser & VRAM Estimation (`llamad-server`)

- [x] 2.1 Create `llamad-server/src/llamad/coordinator/gguf_meta.py` implementing a pure-Python (`struct`) GGUF v2/v3 header reader that extracts `general.architecture`, `general.file_type`, `<arch>.block_count`, `<arch>.attention.head_count`, `<arch>.attention.head_count_kv`, `<arch>.embedding_length`, `<arch>.attention.key_length`, and `<arch>.attention.value_length` while skipping arrays/unrelated keys safely, plus the `estimate_model_vram(path, size_bytes)` function (GGUF formula for `8192` ctx / `q8_0` KV with heuristic fallback) and `file_type` quantization mapping; verify with dedicated unit tests covering synthetic GGUF GQA/MHA headers, `file_type` fallback, and non-GGUF/corrupt fallback.
- [x] 2.2 Integrate `estimate_model_vram` and GGUF `file_type` quantization fallback into `ModelCatalog._scan_ollama` and `ModelCatalog._scan_gguf` in `llamad-server/src/llamad/coordinator/models_scan.py`, and expand `llamad-server/tests/test_models_scan.py` to verify both GGUF-based and heuristic-fallback estimates for Ollama and standalone GGUF models; verify with `uv run pytest -q` across the full `llamad-server` test suite.

## 3. Web Portal Models Table (`llamad-portal`)

- [x] 3.1 Update `llamad-portal/src/api/types.ts` to add `ModelVramEstimate` and extend `Model` with `estimatedVramBytes` and `vramEstimate`; verify TypeScript compilation passes (`npm run build`).
- [x] 3.2 Update `llamad-portal/src/views/ModelsView.tsx` to add an `Est. VRAM` column (formatted in GB with `~` prefix) after `Size` with a hover tooltip displaying the `Weights + KV Cache (8192, q8_0) + Overhead` breakdown and estimation method, and update `llamad-portal/src/App.test.tsx` (and any mock `Model` fixtures in portal tests) to verify the column and tooltip render correctly; verify with `npm test && npm run build`.

## 4. End-to-End Verification

- [x] 4.1 Run full backend (`uv run pytest -q` in `llamad-server`) and frontend (`npm test && npm run build` in `llamad-portal`) suites to confirm contract parity and zero regressions across all tests.
