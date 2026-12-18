# gpu-node-agent Specification

## Purpose

Defines the internal HTTP and Server-Sent Events (SSE) contract (`/agent/v1`) and observable behavior of the GPU node agent deployed on each NVIDIA Linux node, covering shared-token authentication, live GPU telemetry reporting, and local `rpc-server` process lifecycle and log streaming.

## Requirements

### Requirement: Shared bearer token authentication on internal agent endpoints
The GPU node agent SHALL require a valid shared bearer token in the `Authorization: Bearer <token>` header on every `/agent/v1/*` endpoint and reject unauthenticated or invalid requests with HTTP 401.

#### Scenario: Reject request without valid bearer token
- **WHEN** a client sends a request to any `/agent/v1/*` endpoint with a missing or mismatched `Authorization` header
- **THEN** the agent responds with HTTP 401 and a standard JSON error envelope without executing any action

#### Scenario: Accept request with matching bearer token
- **WHEN** the coordinator sends a request to `/agent/v1/status` with the configured `Authorization: Bearer <token>` header
- **THEN** the agent authorizes the request and processes it normally

### Requirement: Live NVIDIA GPU telemetry and node status endpoint
The GPU node agent SHALL expose `GET /agent/v1/status` returning the current `rpc-server` process state and live telemetry for every NVIDIA GPU on the host (index, name, total/used/free VRAM in MB, temperature in Celsius, and utilization percentage).

#### Scenario: Report node status with NVIDIA GPU metrics
- **WHEN** the coordinator sends an authenticated `GET /agent/v1/status` request
- **THEN** the agent returns HTTP 200 with the current `rpc` object (`status`, `pid`, `startedAt`) and a `gpus` array containing telemetry for each detected NVIDIA GPU

#### Scenario: Degrade gracefully when no GPU is detected
- **WHEN** the coordinator sends `GET /agent/v1/status` to a host where GPU telemetry is temporarily unavailable or no GPUs are present
- **THEN** the agent returns HTTP 200 with the current `rpc` state and an empty `gpus` array rather than failing the status check

### Requirement: Controlled rpc-server lifecycle endpoints
The GPU node agent SHALL expose `POST /agent/v1/rpc/start`, `POST /agent/v1/rpc/stop`, and `POST /agent/v1/rpc/restart` to manage the host's `rpc-server` process using only the binary path and bind settings configured locally on the agent, never accepting executable paths or arbitrary shell commands over HTTP.

#### Scenario: Start rpc-server from local agent configuration
- **WHEN** the coordinator sends an authenticated `POST /agent/v1/rpc/start` request while `rpc-server` is stopped
- **THEN** the agent spawns the locally configured `rpc-server` binary without a shell and returns HTTP 200 with `status: "running"`, `pid`, and `startedAt`

#### Scenario: Stop or restart rpc-server
- **WHEN** the coordinator sends an authenticated `POST /agent/v1/rpc/stop` or `POST /agent/v1/rpc/restart` request
- **THEN** the agent stops or restarts the managed `rpc-server` process and returns HTTP 200 with the resulting `rpc` state

#### Scenario: Idempotent start when rpc-server is already running
- **WHEN** the coordinator sends `POST /agent/v1/rpc/start` while `rpc-server` is already running
- **THEN** the agent does not spawn a duplicate process and returns HTTP 200 with the existing running `rpc` state

### Requirement: Real-time rpc-server log streaming via SSE
The GPU node agent SHALL expose `GET /agent/v1/rpc/logs` as an SSE (`text/event-stream`) endpoint supporting an optional `tail` query parameter to replay recent buffered log lines before streaming live `stdout` and `stderr` output.

#### Scenario: Stream rpc-server logs with recent history
- **WHEN** the coordinator connects to `GET /agent/v1/rpc/logs?tail=100` with a valid bearer token
- **THEN** the agent responds with `Content-Type: text/event-stream`, replays up to 100 buffered log lines as `event: log` JSON payloads (`timestamp`, `stream`, `line`), and streams subsequent lines in real time
