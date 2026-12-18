# llamad-backend

Backend en Python + FastAPI para gestionar un clúster GPU distribuido (NVIDIA Linux) con `rpc-server` y `llama-server`. Implementa el contrato público `/api/v1/*` + SSE (`contracts/openapi.yaml`) y el contrato interno `/agent/v1/*` entre el coordinador y los agentes de nodos GPU.

## Instalación

```bash
uv sync --extra dev
```

## Variables de entorno

### Coordinador (`llamad-coordinator`)
| Variable | Defecto | Descripción |
| --- | --- | --- |
| `COORDINATOR_HOST` | `0.0.0.0` | Dirección de escucha del coordinador |
| `COORDINATOR_PORT` | `8080` | Puerto HTTP del coordinador |
| `LLAMA_SERVER_BIN` | `./build/bin/llama-server` | Ruta al binario `llama-server` |
| `RPC_SERVER_BIN` | `./build/bin/rpc-server` | Ruta al binario `rpc-server` (usado para nodos `isLocal: true`) |
| `RPC_SERVER_HOST` | `0.0.0.0` | Host de enlace para `rpc-server` local |
| `RPC_SERVER_PORT` | `50052` | Puerto de enlace para `rpc-server` local |
| `OLLAMA_MODELS_DIR` | `/usr/share/ollama/.ollama/models` | Carpeta raíz de modelos Ollama (`manifests/` + `blobs/`) |
| `GGUF_MODELS_DIRS` | *(vacío)* | Lista separada por `:` de carpetas `.gguf` permitidas (allowlist) |
| `AGENT_TOKEN` | `changeme` | Token Bearer compartido con los agentes GPU remotos |
| `DB_PATH` | `./data/llamad.db` | Ruta del archivo SQLite de persistencia |
| `POLL_INTERVAL_SECONDS` | `2.5` | Intervalo de sondeo de telemetría GPU y `/health` |

### Agente GPU (`llamad-agent`)
| Variable | Defecto | Descripción |
| --- | --- | --- |
| `AGENT_HOST` | `0.0.0.0` | Dirección de escucha del agente |
| `AGENT_PORT` | `9090` | Puerto HTTP del agente |
| `AGENT_TOKEN` | `changeme` | Token Bearer obligatorio (`Authorization: Bearer <token>`) |
| `RPC_SERVER_BIN` | `./build/bin/rpc-server` | Ruta local al binario `rpc-server` |
| `RPC_SERVER_HOST` | `0.0.0.0` | Host de enlace de `rpc-server` |
| `RPC_SERVER_PORT` | `50052` | Puerto de enlace de `rpc-server` |

## Ejecución

### Coordinador
```bash
AGENT_TOKEN="mi-token-secreto" \
LLAMA_SERVER_BIN="/ruta/a/llama-server" \
uv run llamad-coordinator --host 0.0.0.0 --port 8080
```

O directamente con `uvicorn`:
```bash
uv run uvicorn llamad.coordinator.app:create_coordinator_app --factory --host 0.0.0.0 --port 8080
```

### Agente GPU (en cada nodo NVIDIA Linux remoto)
```bash
AGENT_TOKEN="mi-token-secreto" \
RPC_SERVER_BIN="/ruta/a/rpc-server" \
uv run llamad-agent --host 0.0.0.0 --port 9090
```

O directamente con `uvicorn`:
```bash
uv run uvicorn llamad.agent.app:create_agent_app --factory --host 0.0.0.0 --port 9090
```

## Tests

```bash
uv run pytest -q
```
