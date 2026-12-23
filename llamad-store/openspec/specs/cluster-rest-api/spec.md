# cluster-rest-api Specification

## Purpose

Defines the HTTP/REST v1 (`/api/v1`) and Server-Sent Events (SSE) contract between the React web frontend and the coordinator backend for managing GPU cluster nodes (`rpc-server` and live telemetry), discovering local LLM models, managing `llama-server` deployments, and storing reusable deployment presets.

## Requirements

### Requirement: GPU node inventory and telemetry API
The coordinator backend SHALL expose `/api/v1/nodes` endpoints to list, register, inspect, and remove cluster GPU nodes, returning node connectivity status, `rpc-server` process state, and per-GPU telemetry (VRAM total/used/free in MB, temperature in Celsius, and utilization percentage).

#### Scenario: List cluster nodes with live GPU telemetry
- **WHEN** the frontend sends `GET /api/v1/nodes`
- **THEN** the backend returns HTTP 200 with a JSON array of registered nodes including `id`, `name`, `host`, `agentPort`, `rpcPort`, `isLocal`, `status`, `rpc`, and `gpus` telemetry entries

#### Scenario: Register a new GPU node
- **WHEN** the frontend sends `POST /api/v1/nodes` with valid `name`, `host`, `agentPort`, `rpcPort`, and `isLocal` fields
- **THEN** the backend persists the node and returns HTTP 201 with the created node resource

#### Scenario: Remove a registered GPU node
- **WHEN** the frontend sends `DELETE /api/v1/nodes/{id}` for an existing node
- **THEN** the backend removes the node from the inventory and returns HTTP 204

### Requirement: Remote and local rpc-server lifecycle control
The coordinator backend SHALL expose lifecycle endpoints under `/api/v1/nodes/{id}/rpc/` to start, stop, restart, and stream logs from `rpc-server` on each managed GPU node.

#### Scenario: Start rpc-server on a GPU node
- **WHEN** the frontend sends `POST /api/v1/nodes/{id}/rpc/start`
- **THEN** the backend instructs the node agent to start `rpc-server` and returns HTTP 200 with the updated `rpc` status including `status: "running"` and `pid`

#### Scenario: Stop or restart rpc-server on a GPU node
- **WHEN** the frontend sends `POST /api/v1/nodes/{id}/rpc/stop` or `POST /api/v1/nodes/{id}/rpc/restart`
- **THEN** the backend applies the action on the target node and returns HTTP 200 with the resulting `rpc` state

#### Scenario: Stream rpc-server logs via SSE
- **WHEN** the frontend connects to `GET /api/v1/nodes/{id}/rpc/logs`
- **THEN** the backend responds with `Content-Type: text/event-stream` and streams `rpc-server` log lines in real time

#### Scenario: Node agent is unreachable
- **WHEN** the frontend requests an `rpc-server` lifecycle action and the target node agent cannot be reached
- **THEN** the backend returns HTTP 502 with a standard error payload indicating the unreachable agent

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

### Requirement: llama-server deployment lifecycle and command preview
The coordinator backend SHALL expose `/api/v1/deployments` endpoints to preview, create, inspect, stop, restart, delete, and stream logs for `llama-server` instances configured with model path, RPC nodes, tensor split, split mode, GPU layers, context size, flash attention, KV cache quantization, network binding, and extra arguments.

#### Scenario: Preview generated llama-server command without launching
- **WHEN** the frontend sends `POST /api/v1/deployments/preview-command` with a valid deployment configuration
- **THEN** the backend returns HTTP 200 with the validated command string and argument array without starting any process

#### Scenario: Launch a distributed llama-server deployment
- **WHEN** the frontend sends `POST /api/v1/deployments` with a valid model, active RPC nodes, tensor split weights, and available port
- **THEN** the backend spawns `llama-server` with the mapped flags (`-m`, `--rpc`, `-ngl`, `-sm`, `-ts`, `-c`, `-fa`, `-ctk`, `-ctv`, `--host`, `--port`) and returns HTTP 201 with the deployment resource in `starting` or `loading_model` state

#### Scenario: Reject deployment when port is already in use
- **WHEN** the frontend sends `POST /api/v1/deployments` requesting a port already bound by an active deployment
- **THEN** the backend rejects the request with HTTP 409 and error code `PORT_IN_USE`

#### Scenario: Stream llama-server logs via SSE
- **WHEN** the frontend connects to `GET /api/v1/deployments/{id}/logs`
- **THEN** the backend responds with `Content-Type: text/event-stream` and streams `stdout` and `stderr` lines from the `llama-server` process

#### Scenario: Stop, restart, or delete a deployment
- **WHEN** the frontend sends `POST /api/v1/deployments/{id}/stop`, `POST /api/v1/deployments/{id}/restart`, or `DELETE /api/v1/deployments/{id}` on a stopped deployment
- **THEN** the backend transitions the process accordingly and returns the updated deployment state (HTTP 200) or HTTP 204 on deletion

### Requirement: Reusable deployment presets API
The coordinator backend SHALL expose `/api/v1/presets` endpoints to list, create, update, and delete saved `llama-server` deployment configurations.

#### Scenario: Save and retrieve deployment presets
- **WHEN** the frontend sends `POST /api/v1/presets` with a preset name and deployment configuration and later sends `GET /api/v1/presets`
- **THEN** the backend persists the preset, returns HTTP 201 on creation, and includes it in the `GET /api/v1/presets` response

#### Scenario: Update or delete a preset
- **WHEN** the frontend sends `PUT /api/v1/presets/{id}` or `DELETE /api/v1/presets/{id}` for an existing preset
- **THEN** the backend updates the preset (HTTP 200) or deletes it (HTTP 204)

### Requirement: Real-time cluster event stream and uniform error contract
The coordinator backend SHALL expose a global SSE endpoint at `GET /api/v1/events` for live telemetry and status updates, and SHALL return all `4xx`/`5xx` API errors in a uniform JSON envelope (`{ "error": { "code", "message", "details" } }`).

#### Scenario: Subscribe to live cluster events
- **WHEN** the frontend connects to `GET /api/v1/events`
- **THEN** the backend responds with `Content-Type: text/event-stream` and emits `node.metrics`, `node.rpc_status`, and `deployment.status` events as cluster state changes

#### Scenario: Uniform error response envelope
- **WHEN** any `/api/v1/*` request fails validation, conflicts with existing state, or targets a missing resource
- **THEN** the backend responds with the appropriate `4xx`/`5xx` HTTP status and a JSON body containing `error.code`, `error.message`, and `error.details`
