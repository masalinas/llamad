# llamad-server

Python + FastAPI backend for managing a distributed NVIDIA Linux GPU cluster with `rpc-server` and `llama-server`. Implements the public `/api/v1/*` + SSE contract (`contracts/openapi.yaml`) and the internal `/agent/v1/*` contract between the coordinator and GPU node agents.

## Installation

```bash
uv sync --extra dev
```

## Environment Variables

### Coordinator (`llamad-coordinator`)
| Variable | Default | Description |
| --- | --- | --- |
| `COORDINATOR_HOST` | `0.0.0.0` | Coordinator HTTP bind address |
| `COORDINATOR_PORT` | `8080` | Coordinator HTTP port |
| `LLAMA_SERVER_BIN` | `./build/bin/llama-server` | Path to the `llama-server` binary |
| `RPC_SERVER_BIN` | `./build/bin/rpc-server` | Path to the `rpc-server` binary (used for `isLocal: true` nodes) |
| `RPC_SERVER_HOST` | `0.0.0.0` | Bind host for local `rpc-server` |
| `RPC_SERVER_PORT` | `50052` | Bind port for local `rpc-server` |
| `OLLAMA_MODELS_DIR` | `/usr/share/ollama/.ollama/models` | Root directory for Ollama models (`manifests/` + `blobs/`) |
| `GGUF_MODELS_DIRS` | *(empty)* | Colon-separated allowlist of `.gguf` model directories |
| `AGENT_TOKEN` | `changeme` | Shared Bearer token for remote GPU agents |
| `DB_PATH` | `./data/llamad.db` | Path to the SQLite persistence database |
| `POLL_INTERVAL_SECONDS` | `2.5` | Polling interval for GPU telemetry and `/health` checks |

### GPU Node Agent (`llamad-agent`)
| Variable | Default | Description |
| --- | --- | --- |
| `AGENT_HOST` | `0.0.0.0` | Agent HTTP bind address |
| `AGENT_PORT` | `9090` | Agent HTTP port |
| `AGENT_TOKEN` | `changeme` | Required Bearer token (`Authorization: Bearer <token>`) |
| `RPC_SERVER_BIN` | `./build/bin/rpc-server` | Local path to the `rpc-server` binary |
| `RPC_SERVER_HOST` | `0.0.0.0` | Bind host for `rpc-server` |
| `RPC_SERVER_PORT` | `50052` | Bind port for `rpc-server` |

## Running Locally

### Coordinator
```bash
AGENT_TOKEN="my-secret-token" \
LLAMA_SERVER_BIN="/path/to/llama-server" \
uv run llamad-coordinator --host 0.0.0.0 --port 8080
```

Or directly with `uvicorn`:
```bash
uv run uvicorn llamad.coordinator.app:create_coordinator_app --factory --host 0.0.0.0 --port 8080
```

### GPU Node Agent (on each remote NVIDIA Linux node)
```bash
AGENT_TOKEN="my-secret-token" \
RPC_SERVER_BIN="/path/to/rpc-server" \
uv run llamad-agent --host 0.0.0.0 --port 9090
```

Or directly with `uvicorn`:
```bash
uv run uvicorn llamad.agent.app:create_agent_app --factory --host 0.0.0.0 --port 9090
```

## Tests

```bash
uv run pytest -q
```

## Docker (Self-Contained CUDA)

The `Dockerfile` builds a single self-contained image with Python 3.11+, `llamad-server`, `llama-server`, and `rpc-server` compiled from the same pinned `LLAMA_CPP_REF` with CUDA and RPC support.

### Building

```bash
# Automatic: detects host CUDA driver version and local GPU Compute Capability via nvidia-smi
./build.sh -t <youruser>/llamad-server:latest

# Automatic CUDA detection with wide multi-GPU architectures for distribution across nodes
./build.sh --portable -t <youruser>/llamad-server:cuda12.8

# Or build manually by selecting a CUDA variant:
# CUDA 12.8 variant (drivers >= 570, includes native RTX 5090 sm_120)
docker build \
  --build-arg CUDA_VERSION=12.8.1 \
  --build-arg CUDA_ARCHS="75;80;86;89;90;120" \
  --build-arg LLAMA_CPP_REF=b13608 \
  -t <youruser>/llamad-server:cuda12.8 .

# CUDA 12.4 variant (worker nodes with drivers >= 550)
docker build \
  --build-arg CUDA_VERSION=12.4.1 \
  --build-arg CUDA_ARCHS="75;80;86;89;90" \
  --build-arg LLAMA_CPP_REF=b13608 \
  -t <youruser>/llamad-server:cuda12.4 .
```

### Running

```bash
# Coordinator mode (host networking + GPU + SQLite + models)
docker run --rm --gpus all --network host \
  -e AGENT_TOKEN="my-secret-token" \
  -v "$(pwd)/data:/app/data" \
  -v "/usr/share/ollama/.ollama/models:/usr/share/ollama/.ollama/models:ro" \
  <youruser>/llamad-server:cuda12.8 coordinator

# Remote GPU node agent mode
docker run --rm --gpus all --network host \
  -e AGENT_TOKEN="my-secret-token" \
  <youruser>/llamad-server:cuda12.8 agent
```

In particular

```shell
# Coordinator mode (host networking + GPU + SQLite + models)
docker run -d --name llamad-server \
--gpus all --network host \
-e AGENT_TOKEN="simur-secret" \
-v "llamad-server-data:/app/data" \
-v "/usr/share/ollama/.ollama/models:/usr/share/ollama/.ollama/models:ro" \
liquidcomputingio/llamad-server:cuda12.8-1.12 coordinator

# Remote GPU node agent mode
docker run -d --name llamad-worker \
--gpus all \
--network host \
-e AGENT_TOKEN="simur-secret" \
liquidcomputingio/llamad-server:cuda12.8-1.12 agent
```