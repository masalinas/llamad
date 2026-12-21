# Llamad: Gestión de Clúster GPU Distribuido para `llama-server` y `rpc-server`

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![OpenAPI](https://img.shields.io/badge/OpenAPI-3.1.0-6BA539?logo=openapiinitiative&logoColor=white)](./llamad-store/contracts/openapi.yaml)
[![NVIDIA](https://img.shields.io/badge/GPU-NVIDIA%20Linux-76B900?logo=nvidia&logoColor=white)](https://developer.nvidia.com/)

> **Plano de Control Distribuido:** Orquestación web, telemetría GPU en tiempo real y gestión del ciclo de vida de `rpc-server` y `llama-server` sobre un clúster de nodos NVIDIA Linux, diseñado bajo especificación OpenAPI 3.1 y OpenSpec.

---

## 🎯 Propósito del Proyecto

Desplegar modelos LLM grandes (como modelos de 70B cuantizados) repartiendo capas entre varias máquinas con GPUs NVIDIA mediante `llama.cpp` (`rpc-server` + `llama-server`) suele requerir invocar manualmente comandos largos y propensos a error (`-m`, `--rpc`, `-ngl`, `-sm`, `-ts`, `-c`, `-fa`, `-ctk`, `-ctv`, `--host`, `--port`) y sin visibilidad centralizada de la VRAM disponible en cada nodo.

**Llamad** resuelve este problema desacoplando la plataforma en tres piezas claras:

1. **Contrato Formal como Fuente de Verdad (`llamad-store`):** Especificación OpenAPI 3.1.0 (`/api/v1/*` + SSE) en `contracts/openapi.yaml` y capacidades durables en OpenSpec (`cluster-rest-api`, `gpu-node-agent`, `cluster-web-portal`).
2. **Coordinador + Agente GPU en Python/FastAPI (`llamad-backend`):** Un único paquete Python con dos entrypoints (`llamad-coordinator` y `llamad-agent`) que gestiona subprocesos sin shell (`asyncio.create_subprocess_exec`), sondea `/health` de `llama-server`, resuelve manifests/blobs de Ollama y archivos `.gguf`, persiste estado en SQLite y recopila telemetría NVIDIA (`pynvml` con fallback a `nvidia-smi`).
3. **Portal Web Técnico (`llamad-portal`):** SPA en React + TypeScript + Vite + Tailwind CSS con cuatro vistas (**Nodos GPU**, **Despliegues**, **Modelos**, **Presets**), reparto visual de `tensorSplit` (`-ts`) con sliders proporcionales, vista previa del comando en vivo y consolas de logs en tiempo real vía SSE.

---

## 🏗️ Diagrama de Arquitectura y Topología

```text
                                 NAVEGADOR / OPERADOR
                                          |
                                  HTTP (:5173 dev)
                                          v
                  +-----------------------------------------------+
                  |            llamad-portal (React SPA)          |
                  |  * Nodos GPU    * Despliegues                 |
                  |  * Modelos      * Presets                     |
                  |  * Modal Progresivo + Preview + LogDrawer SSE |
                  +-----------------------+-----------------------+
                                          |
                       REST /api/v1/*  +  SSE (/api/v1/events, /logs)
                                          v
+-----------------------------------------------------------------------------------+
|               llamad-coordinator (FastAPI + uvicorn :8080 + SQLite)               |
|                                                                                   |
|  +-----------------------+  +-----------------------+  +-----------------------+  |
|  | DeploymentManager     |  | ModelCatalog          |  | ClusterEventHub (SSE) |  |
|  | - argv exec sin shell |  | - Ollama manifests    |  | - node.metrics        |  |
|  | - 409 PORT_IN_USE     |  | - .gguf allowlist     |  | - node.rpc_status     |  |
|  | - /health polling     |  |                       |  | - deployment.status   |  |
|  +-----------+-----------+  +-----------+-----------+  +-----------+-----------+  |
|              |                          |                          |              |
|              v                          v                          |              |
|  +-----------------------+  +-----------------------+              |              |
|  | Proceso llama-server  |  | Disco local / Ollama  |              |              |
|  | --host 0.0.0.0:8081   |  | blobs/sha256-...      |              |              |
|  +-----------+-----------+  +-----------------------+              |              |
|              |                                                     |              |
|              |  Nodo local (isLocal=true): en-proceso              |              |
+--------------+-----------------------------------------------------+--------------+
               |                                                     |
          RPC TCP (:50052)                           HTTP + SSE (/agent/v1/*)
               |                                     Authorization: Bearer <TOKEN>
               v                                                     v
+-----------------------------------------------------------------------------------+
|                NODO GPU REMOTO (p.ej. ameno.edv.uniovi.es)                        |
|                                                                                   |
|  +----------------------------------+    +-------------------------------------+  |
|  | llamad-agent (FastAPI :9090)     |    | Proceso rpc-server (:50052)         |  |
|  | - GET  /agent/v1/status          |--->| - Arranque/parada controlada        |  |
|  | - POST /agent/v1/rpc/{start|...} |    | - Binario fijado por env local      |  |
|  | - GET  /agent/v1/rpc/logs (SSE)  |    | - Ring buffer + logs stdout/stderr  |  |
|  | - Telemetria: pynvml / nvidia-smi|    +-------------------------------------+  |
|  +----------------------------------+                                             |
+-----------------------------------------------------------------------------------+
```

---

## 📂 Estructura del Workspace

```text
llamad/
├── README.md                              # Esta guía raíz del proyecto
├── llamad-store/                          # Fuente de verdad: contratos y OpenSpec
│   ├── contracts/
│   │   └── openapi.yaml                   # Contrato formal OpenAPI 3.1.0 (/api/v1 + SSE)
│   └── openspec/
│       ├── specs/                         # Especificaciones durables (3 capacidades)
│       │   ├── cluster-rest-api/spec.md
│       │   ├── gpu-node-agent/spec.md
│       │   └── cluster-web-portal/spec.md
│       └── changes/archive/               # Historial de changes archivados
├── llamad-backend/                        # Paquete Python + FastAPI (coordinador y agente)
│   ├── pyproject.toml
│   ├── src/llamad/
│   │   ├── cli.py                         # Entrypoints llamad-coordinator y llamad-agent
│   │   ├── config.py                      # Variables de entorno (pydantic-settings)
│   │   ├── schemas/                       # Modelos Pydantic v2 alineados a OpenAPI
│   │   ├── runtime/                       # Subprocesos, ring buffer, rpc-server, pynvml/nvidia-smi
│   │   ├── agent/                         # FastAPI /agent/v1/* + auth Bearer
│   │   └── coordinator/                   # FastAPI /api/v1/*, SQLite, scanner, deployments, SSE
│   └── tests/                             # Suite pytest (unitarios + E2E coordinador/agente)
└── llamad-portal/                         # SPA React + TypeScript + Vite + Tailwind CSS
    ├── package.json
    ├── vite.config.ts                     # Proxy /api -> http://localhost:8080 en desarrollo
    └── src/
        ├── api/                           # Tipos TS y cliente fetch (ErrorEnvelope)
        ├── hooks/                         # useClusterEvents y useLogStream (SSE)
        ├── components/                    # GpuBar, StatusBadge, LogDrawer, Modales
        └── views/                         # NodesView, DeploymentsView, ModelsView, PresetsView
```

---

## 🚀 Guía de Despliegue Paso a Paso

### 1. Prerrequisitos
* **Linux con GPUs NVIDIA** (driver + `nvidia-smi` / NVML) y binarios compilados de `llama.cpp` (`llama-server` y `rpc-server`).
* **Python 3.11+** y **`uv`** para `llamad-backend`.
* **Node.js 20+** y **`npm`** para `llamad-portal`.

### 2. Instalar y arrancar el Agente GPU (en cada nodo NVIDIA remoto)
Copia o clona `llamad-backend` en el nodo GPU (p. ej. `ameno.edv.uniovi.es`), instala dependencias y lanza el agente con un token compartido:

```bash
cd llamad-backend
uv sync

AGENT_TOKEN="mi-token-secreto-del-cluster" \
RPC_SERVER_BIN="/ruta/a/build/bin/rpc-server" \
RPC_SERVER_HOST="0.0.0.0" \
RPC_SERVER_PORT=50052 \
uv run llamad-agent --host 0.0.0.0 --port 9090
```

> **Seguridad:** El agente nunca acepta rutas de ejecutables ni comandos arbitrarios por HTTP; `RPC_SERVER_BIN` se fija localmente por variable de entorno y todas las peticiones `/agent/v1/*` requieren `Authorization: Bearer <AGENT_TOKEN>`.

### 3. Instalar y arrancar el Coordinador FastAPI
En el nodo coordinador (donde viven los modelos Ollama/GGUF y se lanzará `llama-server`):

```bash
cd llamad-backend
uv sync --extra dev

AGENT_TOKEN="mi-token-secreto-del-cluster" \
LLAMA_SERVER_BIN="/ruta/a/build/bin/llama-server" \
RPC_SERVER_BIN="/ruta/a/build/bin/rpc-server" \
OLLAMA_MODELS_DIR="/usr/share/ollama/.ollama/models" \
GGUF_MODELS_DIRS="/ruta/a/modelos-gguf" \
DB_PATH="./data/llamad.db" \
uv run llamad-coordinator --host 0.0.0.0 --port 8080
```

### 4. Instalar y arrancar el Portal Web React
En modo desarrollo, Vite redirige automáticamente `/api/*` a `http://localhost:8080`:

```bash
cd llamad-portal
npm install
npm run dev
```

Abre `http://localhost:5173` en el navegador. Si el coordinador corre en otra máquina o puerto, configura `VITE_API_BASE_URL=http://<host>:8080`.

---

## 📡 Contrato API y Flujo en Tiempo Real

| Capa | Endpoints principales | Propósito |
| :--- | :--- | :--- |
| **Nodos y RPC** | `GET/POST /api/v1/nodes`, `DELETE /api/v1/nodes/{id}`, `POST /api/v1/nodes/{id}/rpc/{start,stop,restart}`, `GET .../rpc/logs` | Inventario, telemetría GPU en vivo y control remoto/local de `rpc-server` |
| **Modelos** | `GET /api/v1/models`, `POST /api/v1/models/scan` | Resolución de manifests/blobs Ollama (`sha256-*`) y archivos `.gguf` |
| **Despliegues** | `POST /api/v1/deployments/preview-command`, `GET/POST /api/v1/deployments`, `POST .../stop`, `POST .../restart`, `DELETE ...`, `GET .../logs` | Vista previa validada, lanzamiento sin shell, control de puertos (`409 PORT_IN_USE`) y logs SSE |
| **Presets** | `GET/POST /api/v1/presets`, `GET/PUT/DELETE /api/v1/presets/{id}` | Perfiles de despliegue reutilizables persistidos en SQLite |
| **Eventos SSE** | `GET /api/v1/events` | Stream global con eventos `node.metrics`, `node.rpc_status` y `deployment.status` |
| **Agente interno** | `GET /agent/v1/status`, `POST /agent/v1/rpc/{start,stop,restart}`, `GET /agent/v1/rpc/logs` | Comunicación segura coordinador ↔ nodo GPU con Bearer token |

---

## 🧪 Verificación y Tests

### Backend (`llamad-backend`)
Ejecuta la suite completa (unitarios de configuración, esquemas contra `openapi.yaml`, SQLite + reconciliación, escáner Ollama/GGUF, telemetría NVIDIA e integración E2E coordinador + agente):

```bash
cd llamad-backend
uv run pytest -v
```

### Frontend (`llamad-portal`)
Ejecuta los tests de Vitest + React Testing Library y verifica el type-check y bundle de producción:

```bash
cd llamad-portal
npm test
npm run build
```

### Especificaciones OpenSpec (`llamad-store`)
Valida las tres capacidades principales del store compartido:

```bash
cd llamad-store
openspec validate --specs
```

---

## ⚖️ Arquitectura: Solo Coordinador vs. Coordinador + Agente GPU

| Capacidad | Solo Coordinador (Enfoque A) | Coordinador + Agente GPU (Implementado) |
| :--- | :--- | :--- |
| **Lanzar/parar `llama-server` y logs** | ✅ Soportado en el coordinador | ✅ Soportado + sondeo `/health` en vivo |
| **Detectar si `:50052` responde** | ⚠️ Solo healthcheck TCP básico | ✅ Estado de proceso (`running`/`stopped`, PID, logs SSE) |
| **Telemetría real de VRAM / Temp / Carga** | ❌ No disponible en nodos remotos | ✅ En vivo vía `pynvml` / `nvidia-smi` + SSE `node.metrics` |
| **Arrancar/reiniciar `rpc-server` desde la web** | ❌ Requiere SSH manual en cada nodo | ✅ Control directo autenticado (`POST /agent/v1/rpc/*`) |
| **Seguridad en ejecución** | ⚠️ Riesgo si se usa shell | ✅ `create_subprocess_exec` sin shell + allowlist `modelPath` + Bearer token |

## Some captures
Node Design
![Node Design](./llamad-portal/images/node_design.png)

Cluster Design
![Cluster Design](./llamad-portal/images/cluster_design.png)

Model
![Models](./llamad-portal/images/models.png)

Deployment
![Deployment](./llamad-portal/images/deployment.png)

Deployment Design
![Deployment Design](./llamad-portal/images/deployment_design.png)

Cluster Deployment
![Cluster Desployment](./llamad-portal/images/cluster_deployment.png)