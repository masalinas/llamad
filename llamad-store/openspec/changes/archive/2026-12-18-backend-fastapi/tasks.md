# Tasks

## 1. Project Scaffolding, Settings & Shared Schemas (`llamad-backend/`)

- [x] 1.1 Initialize the Python package in `/home/simur/git/llamad/llamad-backend` (`pyproject.toml`, `src/llamad/` layout, `coordinator` and `agent` CLI entrypoints, dependencies: `fastapi`, `uvicorn[standard]`, `httpx`, `pydantic-settings`, `aiosqlite`, `nvidia-ml-py`, `pytest`, `pytest-asyncio`) and verify dependency installation and `python -c "import llamad"` succeed.
- [x] 1.2 Implement `src/llamad/config.py` using `pydantic-settings` for Coordinator and Agent environment variables (`LLAMA_SERVER_BIN`, `RPC_SERVER_BIN`, `RPC_SERVER_HOST`, `RPC_SERVER_PORT`, `OLLAMA_MODELS_DIR`, `GGUF_MODELS_DIRS`, `AGENT_TOKEN`, `AGENT_PORT`, `DB_PATH`, `POLL_INTERVAL_SECONDS`) and verify unit tests cover defaults and env overrides.
- [x] 1.3 Implement Pydantic v2 schemas in `src/llamad/schemas/` matching `contracts/openapi.yaml` (`ErrorEnvelope`, `Node`, `CreateNodeRequest`, `RpcStatus`, `GpuTelemetry`, `Model`, `CreateDeploymentRequest`, `PreviewCommandResponse`, `Deployment`, `PresetInput`, `Preset`, `LogLineEvent`, and SSE event payloads) and verify unit tests validate serialization and constraints against the OpenAPI examples.

## 2. Runtime Primitives & GPU Node Agent (`/agent/v1`)

- [x] 2.1 Implement `src/llamad/runtime/process.py` (`asyncio.create_subprocess_exec` without shell, `collections.deque(maxlen=2000)` ring buffer, live SSE fan-out) and `src/llamad/runtime/rpc_manager.py` (idempotent `start`, `stop`, `restart`, log streaming) and verify unit tests pass using a dummy test script subprocess.
- [x] 2.2 Implement `src/llamad/runtime/gpu_nvidia.py` using `pynvml` with `nvidia-smi` CSV fallback and graceful empty-list degradation, and verify unit tests cover `pynvml`, `nvidia-smi` fallback parsing, and no-GPU environments.
- [x] 2.3 Implement the FastAPI agent app in `src/llamad/agent/app.py` (`/agent/v1/status`, `/agent/v1/rpc/{start,stop,restart,logs}` with constant-time `Authorization: Bearer <AGENT_TOKEN>` verification) and verify `pytest` tests cover `401` on invalid/missing tokens, `200` status/lifecycle responses, idempotent start, and SSE log replay (`?tail=N`).

## 3. Coordinator Storage, Model Discovery & Agent Client

- [x] 3.1 Implement SQLite persistence in `src/llamad/coordinator/db.py` (`nodes`, `presets`, `deployments` tables) plus startup PID/state reconciliation, and verify unit tests confirm CRUD persistence and reconciliation of stale running PIDs after restart.
- [x] 3.2 Implement `src/llamad/coordinator/models_scan.py` to resolve Ollama manifests to `sha256-*` blob paths and scan allowed `.gguf` directories (enforcing `Path.resolve()` allowlist validation), and verify unit tests cover Ollama manifest resolution, `.gguf` discovery, and path-traversal rejection.
- [x] 3.3 Implement `src/llamad/coordinator/agent_client.py` with an async `httpx` client (sending `Authorization: Bearer`) for remote nodes, an in-process adapter for `isLocal: true` nodes, and `502 AGENT_UNREACHABLE` error translation, and verify unit tests cover both remote and local paths plus unreachable-agent failures.

## 4. Coordinator REST API, Deployment Lifecycle & SSE Hub (`/api/v1`)

- [x] 4.1 Implement `src/llamad/coordinator/deployments.py` to build validated `llama-server` `argv` arrays (`-m`, `--rpc`, `-ngl`, `-sm`, `-ts`, `-c`, `-fa`, `-ctk`, `-ctv`, `--host`, `--port`, `extraArgs`), enforce port conflict checks (`409 PORT_IN_USE`), manage process lifecycle, and poll `/health` (`503` -> `loading_model`, `200` -> `running`), and verify unit tests cover command generation, port conflicts, and health state transitions.
- [x] 4.2 Implement the FastAPI coordinator app in `src/llamad/coordinator/app.py` exposing all `/api/v1/*` endpoints (`nodes`, `nodes/{id}/rpc/*`, `models`, `deployments`, `presets`, `events`) with uniform `ErrorEnvelope` exception handlers and background telemetry/status polling to the SSE event hub, and verify API tests cover every endpoint and error code in `contracts/openapi.yaml`.
- [x] 4.3 Document setup, environment variables, and `uvicorn`/CLI commands for running both `coordinator` and `agent` in `/home/simur/git/llamad/llamad-backend/README.md` and verify the documented startup commands work as written.

## 5. End-to-End Integration Verification

- [x] 5.1 Run the full `pytest` suite in `/home/simur/git/llamad/llamad-backend` including an end-to-end integration test spinning up both coordinator and agent ASGI apps (with mocked/dummy binaries) to verify node registration, remote `rpc-server` control, model scan, command preview, deployment launch/stop, preset CRUD, and SSE event delivery.
