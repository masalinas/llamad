# Design

## Context

See `proposal.md` for motivation and scope.

El contrato público REST/SSE ya está definido en `contracts/openapi.yaml` y `openspec/specs/cluster-rest-api/spec.md`. Este diseño concreta cómo implementar el **Coordinador** y el **Agente GPU** en **Python + FastAPI** para un clúster de nodos **NVIDIA Linux** (por ejemplo, coordinador local + `ameno.edv.uniovi.es`).

## Goals / Non-Goals

**Goals:**
- Implementar 100 % del contrato `/api/v1/*` y SSE de `contracts/openapi.yaml` en Python con FastAPI y Pydantic v2.
- Compartir un único paquete Python (`llamad-backend/`) con dos entrypoints (`coordinator` y `agent`) para reutilizar modelos, gestor de subprocesos `asyncio`, ring buffer de logs y helpers SSE.
- Soportar telemetría real de GPUs NVIDIA Linux y control remoto de `rpc-server` mediante HTTP+SSE interno autenticado con token compartido.
- Persistir `nodes`, `presets` y metadatos de `deployments` en SQLite con reconciliación al arrancar, y configurar binarios/directorios exclusivamente vía variables de entorno.

**Non-Goals:**
- Soporte para GPUs AMD/ROCm o Apple Silicon en v1 (el clúster objetivo es NVIDIA Linux).
- Autenticación multiusuario o RBAC en la API pública `/api/v1/*`.
- Implementación del frontend React (vive en `frontend/` y se aborda en su propio change).

## Decisions

### 1. Paquete Python único con dos entrypoints (`coordinator` y `agent`)

```text
  llamad-backend/
  +-- pyproject.toml
  +-- src/llamad/
      +-- config.py            # pydantic-settings (variables de entorno)
      +-- schemas/             # Modelos Pydantic alineados a contracts/openapi.yaml
      +-- runtime/
      |   +-- process.py       # asyncio.create_subprocess_exec + ring buffer + SSE fan-out
      |   +-- gpu_nvidia.py    # pynvml con fallback a nvidia-smi CSV
      |   +-- rpc_manager.py   # Ciclo de vida de rpc-server (reutilizado en agente y local)
      +-- agent/
      |   +-- app.py           # FastAPI /agent/v1/* + middleware Bearer token
      +-- coordinator/
          +-- app.py           # FastAPI /api/v1/* + SSE /api/v1/events
          +-- db.py            # SQLite (aiosqlite) para nodes, presets, deployments
          +-- models_scan.py   # Resolucion manifests/blobs Ollama + carpetas .gguf
          +-- deployments.py   # Mapeo flags llama-server + /health polling
          +-- agent_client.py  # Cliente httpx async + adaptador in-process para isLocal
```

- **Motivo**: Evita duplicar la lógica de subprocesos, ring buffers de logs, modelos Pydantic y telemetría NVIDIA entre coordinador y agente.
- **Nodo local (`isLocal: true`)**: El coordinador reutiliza directamente `rpc_manager.py` y `gpu_nvidia.py` en-proceso mediante un adaptador local, evitando levantar dos daemons en la máquina coordinadora.
- **Alternativa descartada**: Dos repositorios/paquetes separados o usar Go/Node.js (el usuario definió Python + FastAPI como stack del proyecto).

### 2. Protocolo interno HTTP + SSE (`/agent/v1`) con token compartido

- **Endpoints del agente**:
  - `GET /agent/v1/status` -> `{ rpc: RpcStatus, gpus: GpuTelemetry[] }`
  - `POST /agent/v1/rpc/start`, `POST /agent/v1/rpc/stop`, `POST /agent/v1/rpc/restart` -> `RpcStatus`
  - `GET /agent/v1/rpc/logs?tail=N` -> `text/event-stream` (`event: log`)
- **Seguridad**:
  - Cabecera obligatoria `Authorization: Bearer <AGENT_TOKEN>` validada con comparación en tiempo constante (`hmac.compare_digest`).
  - El agente jamás acepta rutas de ejecutables ni argumentos arbitrarios por HTTP: usa `RPC_SERVER_BIN`, `RPC_SERVER_HOST` y `RPC_SERVER_PORT` desde su entorno local.
- **Errores de conectividad**: Si `httpx` falla por timeout o conexión rechazada al agente, el coordinador traduce el fallo a `502 Bad Gateway` con `code: "AGENT_UNREACHABLE"` conforme a `contracts/openapi.yaml`.
- **Alternativa descartada**: gRPC o túneles SSH bajo demanda (añaden fricción operativa y dependencias extra sin beneficio frente a FastAPI + `httpx`).

### 3. Telemetría NVIDIA Linux (`pynvml` con fallback a `nvidia-smi`)

- **Motivo**: `nvidia-ml-py` (`pynvml`) lee VRAM total/usada/libre, temperatura y utilización en memoria sin hacer `fork` cada 2-3 segundos. Si `pynvml` no puede inicializarse, un fallback a `nvidia-smi --query-gpu=index,name,memory.total,memory.used,memory.free,temperature.gpu,utilization.gpu --format=csv,noheader,nounits` garantiza resiliencia.
- **Polling y Event Hub**: Un bucle en segundo plano (`asyncio.Task`) en el coordinador consulta cada ~2-3s a los agentes (y al adaptador local) y al endpoint `GET /health` de cada `llama-server` activo (`503` -> `loading_model`, `200` -> `running`), publicando eventos `node.metrics`, `node.rpc_status` y `deployment.status` a todos los suscriptores de `GET /api/v1/events`.

### 4. Persistencia en SQLite, configuración por entorno y seguridad de ejecución

- **SQLite (`DB_PATH`, p. ej. `./data/llamad.db`)**: Tablas `nodes`, `presets` y `deployments` (con la configuración JSON del despliegue). Sin servicios externos y con escrituras atómicas.
- **Reconciliación al arrancar**: El coordinador marca como `stopped`/`error` cualquier despliegue cuyo PID persistido ya no exista, y sondea los agentes para sincronizar el estado real de `rpc-server`.
- **Variables de entorno (`pydantic-settings`)**:
  - Coordinador: `LLAMA_SERVER_BIN`, `RPC_SERVER_BIN`, `OLLAMA_MODELS_DIR` (defecto `/usr/share/ollama/.ollama/models`), `GGUF_MODELS_DIRS`, `AGENT_TOKEN`, `DB_PATH`, `POLL_INTERVAL_SECONDS`.
  - Agente: `RPC_SERVER_BIN`, `RPC_SERVER_HOST`, `RPC_SERVER_PORT`, `AGENT_TOKEN`, `AGENT_PORT` (defecto `9090`).
- **Ejecución segura**: Tanto `llama-server` como `rpc-server` se lanzan siempre con `asyncio.create_subprocess_exec(*argv)` (sin shell). `modelPath` se valida con `Path.resolve()` comprobando que pertenece a `OLLAMA_MODELS_DIR` o a alguna carpeta de `GGUF_MODELS_DIRS`.

## Risks / Trade-offs

- **Tráfico HTTP interno sin TLS en red universitaria** -> El token Bearer protege contra accesos no autorizados en la LAN, pero si el tráfico atraviesa segmentos no confiables conviene añadir HTTPS/reverse proxy o WireGuard/SSH port-forwarding en despliegue.
- **Consumo de memoria por logs extensos de `llama-server` o `rpc-server`** -> Mantener un `collections.deque(maxlen=2000)` por proceso como ring buffer en memoria para `?tail=N`, descartando líneas antiguas automáticamente.
- **Desincronización si `llama-server` tarda varios minutos en cargar un modelo 70B** -> El coordinador mantiene el despliegue en `loading_model` mientras `/health` devuelva `503` y el proceso siga vivo, evitando falsos positivos de error por timeout corto.
