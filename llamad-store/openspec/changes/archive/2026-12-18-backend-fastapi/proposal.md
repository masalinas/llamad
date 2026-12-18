# Proposal

## Why

Con el contrato público REST/SSE ya definido y archivado en `contracts/openapi.yaml` y `openspec/specs/cluster-rest-api/spec.md`, se necesita diseñar e implementar el backend en Python con FastAPI que dé soporte real a la gestión del clúster GPU distribuido (`rpc-server` + `llama-server`) y defina el contrato interno entre el coordinador y el agente de cada nodo NVIDIA Linux.

## What Changes

- Se diseña e implementa un único paquete Python con FastAPI y dos entrypoints (`coordinator` y `agent`) que comparten modelos Pydantic, gestión asíncrona de subprocesos y utilidades SSE.
- **Coordinador (`coordinator`)**: implementa la API pública `/api/v1/*` y los streams SSE (`/api/v1/events`, `/logs`), gestiona el ciclo de vida de `llama-server` (ejecución sin shell, sondeo `/health` para transicionar `starting` -> `loading_model` -> `running`), descubre modelos locales (manifests/blobs de Ollama y carpetas `.gguf` permitidas), persiste `nodes`, `presets` y `deployments` en SQLite con reconciliación al arrancar, y gestiona el nodo local (`isLocal: true`) en-proceso.
- **Agente GPU (`agent`)**: expone una API interna HTTP + SSE (`/agent/v1/*`) protegida por token compartido (`Authorization: Bearer <AGENT_TOKEN>`) para recopilar telemetría real de GPUs NVIDIA Linux (`pynvml` con fallback a `nvidia-smi`) y controlar `rpc-server` (`start`, `stop`, `restart`, streaming de logs) usando exclusivamente la ruta de binario configurada localmente por variables de entorno.

## Capabilities

### New Capabilities

- `gpu-node-agent`: Contrato interno HTTP + SSE (`/agent/v1`) y comportamiento del agente en nodos GPU NVIDIA Linux para autenticación por token compartido, telemetría GPU en vivo y control del ciclo de vida y logs de `rpc-server`.

### Modified Capabilities

<!-- Ninguna: los requisitos de `cluster-rest-api` no cambian; este backend los implementa conforme a `openspec/specs/cluster-rest-api/spec.md` y `contracts/openapi.yaml`. -->

## Impact

- **Backend (`llamad-backend/` en `/home/simur/git/llamad/llamad-backend`)**: nuevo paquete Python (FastAPI, `uvicorn`, `httpx`, `pydantic-settings`, `aiosqlite`/`sqlite3`, `nvidia-ml-py`) con dos entrypoints (`coordinator` y `agent`) configurables por variables de entorno (`LLAMA_SERVER_BIN`, `RPC_SERVER_BIN`, `OLLAMA_MODELS_DIR`, `GGUF_MODELS_DIRS`, `AGENT_TOKEN`, `DB_PATH`).
- **Nodos GPU NVIDIA Linux**: despliegan el agente ligero con `AGENT_TOKEN` y `RPC_SERVER_BIN` configurados localmente.
- **Store común (`llamad-store`)**: añade la especificación durable `gpu-node-agent` para el contrato interno coordinador–agente junto a la existente `cluster-rest-api`.
