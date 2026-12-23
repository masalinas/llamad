# cluster-web-portal Specification

## Purpose

Defines the observable user-facing behaviors of the web control plane portal for managing distributed GPU cluster nodes, live GPU telemetry, local LLM model catalogs, `llama-server` deployments with visual tensor split configuration and command preview, reusable presets, and real-time SSE log/event streams.

## Requirements

### Requirement: Four-view cluster navigation and real-time event synchronization
The web portal SHALL provide navigation across four primary views (GPU Nodes, Deployments, Models, and Presets) plus a persistent action to open the New Deployment modal, and SHALL maintain a live Server-Sent Events subscription to `/api/v1/events` that updates GPU telemetry, `rpc-server` status, and deployment states in real time.

#### Scenario: Navigate between primary cluster views
- **WHEN** the user selects Nodes, Deployments, Models, or Presets from the navigation sidebar
- **THEN** the portal displays the corresponding view without losing the active `/api/v1/events` SSE connection

#### Scenario: Live update of GPU telemetry and deployment status from SSE
- **WHEN** the backend emits `node.metrics`, `node.rpc_status`, or `deployment.status` events over `/api/v1/events`
- **THEN** the portal updates the affected node VRAM/temperature/utilization gauges, `rpc-server` badge, or deployment status badge in place without requiring a page reload

### Requirement: GPU nodes view with telemetry and rpc-server controls
The web portal SHALL display registered GPU nodes with connectivity status, per-GPU telemetry (VRAM used/total, temperature, utilization), controls to register or remove nodes, lifecycle actions for `rpc-server` (`start`, `stop`, `restart`), and an SSE log viewer drawer for each node's `rpc-server`.

#### Scenario: Register and control rpc-server on a GPU node
- **WHEN** the user submits a valid new GPU node form and clicks Start on that node's `rpc-server` control
- **THEN** the portal sends `POST /api/v1/nodes` and `POST /api/v1/nodes/{id}/rpc/start`, updating the node card with the returned status and PID

#### Scenario: Display actionable error when node agent is unreachable
- **WHEN** an `rpc-server` action fails with HTTP 502 and error code `AGENT_UNREACHABLE`
- **THEN** the portal displays the error message from the standard error envelope without crashing the view

### Requirement: Progressive New Deployment modal with visual tensor split and command preview
The web portal SHALL provide a progressive New Deployment modal organized into Model selection, Nodes and tensor split (`--rpc`, `-sm`, `-ts` proportional sliders), Network and Context (`--host`, `--port`, `-c`), collapsible Optimization and Memory (`-ngl`, `-fa`, `-ctk`, `-ctv`, `extraArgs`), a live command preview backed by `POST /api/v1/deployments/preview-command`, and actions to save as a preset or launch `llama-server`.

#### Scenario: Preview generated llama-server command before launch
- **WHEN** the user selects a model, enables one or more nodes, adjusts tensor split weights, and edits deployment parameters in the modal
- **THEN** the portal requests `POST /api/v1/deployments/preview-command` and displays the returned command string in the preview pane

#### Scenario: Handle port conflict on deployment launch
- **WHEN** the user launches a deployment on a port already occupied by an active deployment and the backend responds with HTTP 409 (`PORT_IN_USE`)
- **THEN** the portal keeps the modal open and displays the `PORT_IN_USE` error message so the user can adjust the port

### Requirement: Deployments view with lifecycle actions, endpoint copy, and live logs
The web portal SHALL list `llama-server` deployments with their lifecycle state (`starting`, `loading_model`, `running`, `stopping`, `stopped`, `error`), configuration summary, endpoint URL copy/open action, lifecycle buttons (`stop`, `restart`, `delete` when stopped), and an SSE log viewer drawer connected to `GET /api/v1/deployments/{id}/logs`.

#### Scenario: Open live logs drawer for a deployment
- **WHEN** the user clicks Logs on a deployment card
- **THEN** the portal opens a monospace log drawer connected to `GET /api/v1/deployments/{id}/logs` and renders incoming `stdout` and `stderr` lines in real time

#### Scenario: Copy endpoint URL and stop a running deployment
- **WHEN** the user clicks the copy endpoint action or clicks Stop on an active deployment
- **THEN** the portal copies `endpointUrl` to the clipboard or sends `POST /api/v1/deployments/{id}/stop` and reflects the updated `stopped` state

### Requirement: Models catalog and reusable presets management
The web portal SHALL display discovered Ollama and GGUF models—including on-disk `Size` and approximate runtime `Est. VRAM` in GB with a component breakdown tooltip—with a Rescan trigger (`POST /api/v1/models/scan`) and quick-deploy action, and SHALL provide full CRUD management for presets (`/api/v1/presets`) including loading any saved preset directly into the New Deployment modal.

#### Scenario: Display estimated VRAM column and breakdown tooltip in Models catalog
- **WHEN** the user opens the Models view and models are returned by `/api/v1/models`
- **THEN** each model row displays both its on-disk `Size` in GB and its approximate `Est. VRAM` in GB (for the default `8192` context / `q8_0` KV baseline), with a tooltip showing the `Weights + KV Cache + Overhead` breakdown and whether the estimate came from GGUF metadata or heuristic fallback

#### Scenario: Rescan models and prefill New Deployment modal
- **WHEN** the user clicks Rescan Models and then clicks Deploy on a discovered model
- **THEN** the portal refreshes the list via `POST /api/v1/models/scan` and opens the New Deployment modal prefilled with that model's `path`

#### Scenario: Load, edit, or delete a saved preset
- **WHEN** the user selects a preset to load into the New Deployment modal, edits it via `PUT /api/v1/presets/{id}`, or deletes it via `DELETE /api/v1/presets/{id}`
- **THEN** the portal applies the preset configuration to the form or persists the update/deletion and refreshes the presets list
