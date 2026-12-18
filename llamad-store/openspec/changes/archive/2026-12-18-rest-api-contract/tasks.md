# Tasks

## 1. Contract Foundation & Common Schemas

- [x] 1.1 Create `contracts/openapi.yaml` with OpenAPI 3.1.0 metadata (`openapi`, `info`, `servers`, `tags`) and shared schemas/responses (`ErrorEnvelope`, `ErrorDetail`, `RpcStatus`, `GpuTelemetry`, and reusable `400`, `404`, `409`, `500`, `502` responses) and verify the file parses cleanly with `python3 -c "import yaml; yaml.safe_load(open('contracts/openapi.yaml'))"`.

## 2. Nodes, RPC Lifecycle & Models Endpoints

- [x] 2.1 Add `/api/v1/nodes`, `/api/v1/nodes/{id}`, and `/api/v1/nodes/{id}/rpc/{start,stop,restart,logs}` paths and schemas (`Node`, `CreateNodeRequest`, `RpcActionResponse`, `text/event-stream` log stream) matching `spec.md` and `design.md`, and verify all node and RPC operations and status codes (`200`, `201`, `204`, `502`) are present in `contracts/openapi.yaml`.
- [x] 2.2 Add `/api/v1/models` and `/api/v1/models/scan` paths and schemas (`Model`, `ModelSource`) for Ollama manifests and `.gguf` discovery, and verify both operations and required model fields (`id`, `name`, `source`, `path`, `sizeBytes`, `quantization`) are defined in `contracts/openapi.yaml`.

## 3. Deployments, Presets & Cluster Events Endpoints

- [x] 3.1 Add `/api/v1/deployments`, `/api/v1/deployments/preview-command`, `/api/v1/deployments/{id}`, and `/api/v1/deployments/{id}/{stop,restart,logs}` paths and schemas (`Deployment`, `CreateDeploymentRequest`, `DeploymentNodeSplit`, `PreviewCommandResponse`, `text/event-stream` log stream) including `409 PORT_IN_USE`, and verify all deployment endpoints and `llama-server` configuration fields are defined in `contracts/openapi.yaml`.
- [x] 3.2 Add `/api/v1/presets`, `/api/v1/presets/{id}`, and global SSE `GET /api/v1/events` (`node.metrics`, `node.rpc_status`, `deployment.status` event payload schemas), and verify all preset CRUD operations (`200`, `201`, `204`) and SSE event definitions are present in `contracts/openapi.yaml`.

## 4. Contract Validation

- [x] 4.1 Validate `contracts/openapi.yaml` via a Python verification check confirming valid YAML, OpenAPI 3.1.0 top-level structure, zero unresolved `$ref` pointers, full endpoint/status-code coverage of `specs/cluster-rest-api/spec.md`, and `jsonschema` conformance of all examples against their component schemas.
