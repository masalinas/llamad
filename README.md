# Llamad: Distributed GPU Cluster Manager for `llama-server` and `rpc-server`

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![OpenAPI](https://img.shields.io/badge/OpenAPI-3.1.0-6BA539?logo=openapiinitiative&logoColor=white)](./llamad-store/contracts/openapi.yaml)
[![NVIDIA](https://img.shields.io/badge/GPU-NVIDIA%20Linux-76B900?logo=nvidia&logoColor=white)](https://developer.nvidia.com/)
[![Docker](https://img.shields.io/badge/Docker-CUDA%20%2B%20Compose-2496ED?logo=docker&logoColor=white)](./llamad-store/deploy/compose.yaml)

> **Distributed Control Plane:** Web orchestration, real-time GPU telemetry, and lifecycle management for `rpc-server` and `llama-server` across a cluster of NVIDIA Linux nodes, designed under OpenAPI 3.1 and OpenSpec governance and delivered as self-contained Docker images.

![llamad](./llamad-store/images/llamad-overview.png)

---

## 🎯 Project Purpose

Deploying large LLMs (such as quantized 70B models) by splitting layers across multiple NVIDIA GPU hosts with `llama.cpp` (`rpc-server` + `llama-server`) usually requires running long, error-prone CLI commands (`-m`, `--rpc`, `-ngl`, `-sm`, `-ts`, `-c`, `-fa`, `-ctk`, `-ctv`, `--host`, `--port`) with no centralized visibility into available VRAM per node.

**Llamad** solves this by decoupling the platform into three repositories:

1. **Formal Contract & Governance Store (`llamad-store`):** Authoritative OpenAPI 3.1.0 specification (`/api/v1/*` + SSE) in `contracts/openapi.yaml`, durable OpenSpec capabilities (`cluster-rest-api`, `gpu-node-agent`, `cluster-web-portal`, `container-delivery`), profile-based Docker Compose bundle (`deploy/`), and technical PDF documentation (`docs/doc-tech.pdf`).
2. **Coordinator + GPU Agent in Python/FastAPI (`llamad-server`):** A single Python package and self-contained multi-CUDA Docker image with two entrypoints (`llamad-coordinator` and `llamad-agent`) that manages shell-free subprocesses (`asyncio.create_subprocess_exec`), polls `llama-server`'s `/health`, resolves Ollama manifests/blobs and `.gguf` files, persists state in SQLite, and collects NVIDIA telemetry (`pynvml` with `nvidia-smi` fallback).
3. **Web Operator Portal (`llamad-portal`):** React + TypeScript + Vite + Tailwind CSS SPA (packaged behind Nginx with unbuffered SSE proxying) with four views (**GPU Nodes**, **Deployments**, **Models**, **Presets**), proportional `tensorSplit` (`-ts`) sliders, live command preview, and real-time SSE log drawers.

---

## 🏗️ Architecture & Topology Diagram

```text
                                 BROWSER / OPERATOR
                                          |
                                  HTTP (:5173)
                                          v
                  +-----------------------------------------------+
                  |     llamad-portal (React SPA / Nginx SSE)     |
                  |  * GPU Nodes    * Deployments                 |
                  |  * Models       * Presets                     |
                  |  * Progressive Modal + Preview + SSE Logs     |
                  +-----------------------+-----------------------+
                                          |
                       REST /api/v1/*  +  SSE (/api/v1/events, /logs)
                                          v
+-----------------------------------------------------------------------------------+
|               llamad-coordinator (FastAPI + uvicorn :8080 + SQLite)               |
|                                                                                   |
|  +-----------------------+  +-----------------------+  +-----------------------+  |
|  | DeploymentManager     |  | ModelCatalog          |  | ClusterEventHub (SSE) |  |
|  | - no-shell argv exec  |  | - Ollama manifests    |  | - node.metrics        |  |
|  | - 409 PORT_IN_USE     |  | - .gguf allowlist     |  | - node.rpc_status     |  |
|  | - /health polling     |  |                       |  | - deployment.status   |  |
|  +-----------+-----------+  +-----------+-----------+  +-----------+-----------+  |
|              |                          |                          |              |
|              v                          v                          |              |
|  +-----------------------+  +-----------------------+              |              |
|  | llama-server process  |  | Local disk / Ollama   |              |              |
|  | --host 0.0.0.0:8081   |  | blobs/sha256-...      |              |              |
|  +-----------+-----------+  +-----------------------+              |              |
|              |                                                     |              |
|              |  Local node (isLocal=true): in-process              |              |
+--------------+-----------------------------------------------------+--------------+
               |                                                     |
          RPC TCP (:50052)                           HTTP + SSE (/agent/v1/*)
               |                                     Authorization: Bearer <TOKEN>
               v                                                     v
+-----------------------------------------------------------------------------------+
|                REMOTE GPU NODE (e.g. ameno.edv.uniovi.es)                         |
|                                                                                   |
|  +----------------------------------+    +-------------------------------------+  |
|  | llamad-agent (FastAPI :9090)     |    | rpc-server process (:50052)         |  |
|  | - GET  /agent/v1/status          |--->| - Controlled start/stop/restart     |  |
|  | - POST /agent/v1/rpc/{start|...} |    | - Binary pinned by local env var    |  |
|  | - GET  /agent/v1/rpc/logs (SSE)  |    | - Ring buffer + stdout/stderr logs  |  |
|  | - Telemetry: pynvml / nvidia-smi |    +-------------------------------------+  |
|  +----------------------------------+                                             |
+-----------------------------------------------------------------------------------+
```

---

## 📂 Workspace Layout

```text
llamad/
├── README.md                              # Root multi-repo guide
├── llamad-store/                          # Source of truth: contracts, specs, deploy, docs
│   ├── contracts/
│   │   └── openapi.yaml                   # Authoritative OpenAPI 3.1.0 contract (/api/v1 + SSE)
│   ├── deploy/
│   │   ├── compose.yaml                   # Host-networked Compose (`coordinator` & `agent` profiles)
│   │   ├── .env.example                   # Environment template for Docker deployment
│   │   ├── publish.sh                     # Local Docker Hub build/push script (with --auto)
│   │   └── README.md                      # Docker publishing & deployment guide
│   ├── docs/
│   │   ├── generate_tech_pdf.py           # Deterministic two-pass technical PDF generator
│   │   └── doc-tech.pdf                   # Generated A4 technical architecture manual
│   └── openspec/
│       ├── specs/                         # Durable master specifications (4 capabilities)
│       │   ├── cluster-rest-api/spec.md
│       │   ├── gpu-node-agent/spec.md
│       │   ├── cluster-web-portal/spec.md
│       │   └── container-delivery/spec.md
│       └── changes/archive/               # Archived change history
├── llamad-server/                         # Python + FastAPI package (coordinator & GPU agent)
│   ├── Dockerfile                         # Self-contained multi-CUDA + llama.cpp + Python image
│   ├── build.sh                           # Auto-detects host CUDA & GPU compute_cap via nvidia-smi
│   ├── .github/workflows/docker-publish.yml
│   ├── pyproject.toml
│   ├── src/llamad/
│   │   ├── cli.py                         # Entrypoints: llamad, llamad-coordinator, llamad-agent
│   │   ├── config.py                      # Environment configuration (pydantic-settings)
│   │   ├── schemas/                       # Strict Pydantic v2 models aligned to OpenAPI
│   │   ├── runtime/                       # Subprocesses, ring buffer, rpc-server, pynvml/nvidia-smi
│   │   ├── agent/                         # FastAPI /agent/v1/* + Bearer token auth
│   │   └── coordinator/                   # FastAPI /api/v1/*, SQLite, scanner, deployments, SSE
│   └── tests/                             # Pytest suite (unit + coordinator/agent E2E)
└── llamad-portal/                         # React + TypeScript + Vite + Tailwind CSS SPA
    ├── Dockerfile                         # Multi-stage Node 22 -> Nginx 1.27 Alpine image
    ├── nginx.conf.template                # SPA fallback + unbuffered /api/* SSE proxy
    ├── .github/workflows/docker-publish.yml
    ├── package.json
    ├── vite.config.ts                     # Dev proxy /api -> http://localhost:8080
    └── src/
        ├── api/                           # TS types and fetch client (ErrorEnvelope)
        ├── hooks/                         # useClusterEvents and useLogStream (SSE)
        ├── components/                    # GpuBar, StatusBadge, LogDrawer, Modals
        └── views/                         # NodesView, DeploymentsView, ModelsView, PresetsView
```

---

## 🐳 Docker Compose Deployment (Recommended)

Prerequisites on GPU hosts: Docker Engine, Docker Compose v2, and the NVIDIA Container Toolkit.

```bash
cd llamad-store/deploy
cp .env.example .env
# Set DOCKERHUB_NAMESPACE, AGENT_TOKEN, and LLAMAD_SERVER_TAG (cuda12.8 or cuda12.4)

# On the coordinator host (starts llamad-coordinator + llamad-portal on host networking)
docker compose --profile coordinator pull
docker compose --profile coordinator up -d

# On each remote GPU worker host (starts llamad-agent + rpc-server on :9090 / :50052)
docker compose --profile agent pull
docker compose --profile agent up -d
```

See [llamad-store/deploy/README.md](./llamad-store/deploy/README.md) for local publishing (`publish.sh`) and GitHub Actions CI details.

---

## 🚀 Local Bare-Metal Startup Guide

### 1. Prerequisites
* **NVIDIA Linux hosts** (driver + `nvidia-smi` / NVML) and compiled `llama.cpp` binaries (`llama-server` and `rpc-server`).
* **Python 3.11+** and **`uv`** for `llamad-server`.
* **Node.js 20+** and **`npm`** for `llamad-portal`.

### 2. Install and start the GPU Node Agent (on each remote NVIDIA node)
Clone `llamad-server` on the GPU node (e.g. `ameno.edv.uniovi.es`), install dependencies, and start the agent with a shared token:

```bash
cd llamad-server
uv sync

AGENT_TOKEN="my-cluster-secret-token" \
RPC_SERVER_BIN="/path/to/build/bin/rpc-server" \
RPC_SERVER_HOST="0.0.0.0" \
RPC_SERVER_PORT=50052 \
uv run llamad-agent --host 0.0.0.0 --port 9090
```

> **Security:** The agent never accepts executable paths or arbitrary shell commands over HTTP; `RPC_SERVER_BIN` is pinned locally via environment variable and every `/agent/v1/*` request requires `Authorization: Bearer <AGENT_TOKEN>`.

### 3. Install and start the FastAPI Coordinator
On the coordinator host (where Ollama/GGUF models live and `llama-server` runs):

```bash
cd llamad-server
uv sync --extra dev

AGENT_TOKEN="my-cluster-secret-token" \
LLAMA_SERVER_BIN="/path/to/build/bin/llama-server" \
RPC_SERVER_BIN="/path/to/build/bin/rpc-server" \
OLLAMA_MODELS_DIR="/usr/share/ollama/.ollama/models" \
GGUF_MODELS_DIRS="/path/to/gguf-models" \
DB_PATH="./data/llamad.db" \
uv run llamad-coordinator --host 0.0.0.0 --port 8080
```

### 4. Install and start the React Web Portal
In development mode, Vite automatically proxies `/api/*` to `http://localhost:8080`:

```bash
cd llamad-portal
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. If the coordinator runs on a different host or port, set `VITE_API_BASE_URL=http://<host>:8080`.

---

## 📡 API Contract & Real-Time Flow

| Layer | Key Endpoints | Purpose |
| :--- | :--- | :--- |
| **Nodes & RPC** | `GET/POST /api/v1/nodes`, `DELETE /api/v1/nodes/{id}`, `POST /api/v1/nodes/{id}/rpc/{start,stop,restart}`, `GET .../rpc/logs` | Inventory, live GPU telemetry, and local/remote `rpc-server` control |
| **Models** | `GET /api/v1/models`, `POST /api/v1/models/scan` | Ollama manifest/blob resolution (`sha256-*`) and `.gguf` discovery |
| **Deployments** | `POST /api/v1/deployments/preview-command`, `GET/POST /api/v1/deployments`, `POST .../stop`, `POST .../restart`, `DELETE ...`, `GET .../logs` | Validated preview, no-shell launch, port conflict guard (`409 PORT_IN_USE`), and SSE logs |
| **Presets** | `GET/POST /api/v1/presets`, `GET/PUT/DELETE /api/v1/presets/{id}` | Reusable deployment profiles persisted in SQLite |
| **SSE Events** | `GET /api/v1/events` | Global stream emitting `node.metrics`, `node.rpc_status`, and `deployment.status` |
| **Internal Agent** | `GET /agent/v1/status`, `POST /agent/v1/rpc/{start,stop,restart}`, `GET /agent/v1/rpc/logs` | Authenticated coordinator ↔ GPU node communication via Bearer token |

---

## 🧪 Verification & Tests

### Backend (`llamad-server`)
Run the full test suite (config, OpenAPI schema parity, SQLite + reconciliation, Ollama/GGUF scanner, NVIDIA telemetry, and coordinator/agent E2E):

```bash
cd llamad-server
uv run pytest -v
```

### Frontend (`llamad-portal`)
Run Vitest + React Testing Library tests and verify TypeScript type-checking and the production bundle:

```bash
cd llamad-portal
npm test
npm run build
```

### OpenSpec Specifications (`llamad-store`)
Validate all four master capabilities in the shared store:

```bash
cd llamad-store
openspec validate --specs
```

---

## ⚖️ Architecture: Coordinator-Only vs. Coordinator + GPU Agent

| Capability | Coordinator-Only (Approach A) | Coordinator + GPU Agent (Implemented) |
| :--- | :--- | :--- |
| **Start/stop `llama-server` & logs** | ✅ Supported on coordinator | ✅ Supported + live `/health` polling |
| **Detect `:50052` availability** | ⚠️ Basic TCP check only | ✅ Process state (`running`/`stopped`), PID, SSE logs |
| **Live VRAM / Temp / Utilization** | ❌ Unavailable on remote nodes | ✅ Live via `pynvml` / `nvidia-smi` + SSE `node.metrics` |
| **Start/restart `rpc-server` from UI** | ❌ Requires manual SSH per node | ✅ Direct authenticated control (`POST /agent/v1/rpc/*`) |
| **Execution security** | ⚠️ Risk if shell is used | ✅ No-shell `create_subprocess_exec` + `modelPath` allowlist + Bearer token |

## Screenshots

1. Node Form

   ![Node](./llamad-portal/images/node_form.png)

2. Cluster Nodes

   ![Cluster Nodes](./llamad-portal/images/cluster_nodes.png)

3. List of Models

   ![Models](./llamad-portal/images/models.png)

4. Deployment Form

   ![Deployment Form](./llamad-portal/images/deployment_form.png)

5. List of deployments

   ![Deployment](./llamad-portal/images/deployments.png)

6. List of Presets

   ![Presets](./llamad-portal/images/presets.png)

7. Llama CLI

   ![Llama CLI](./llamad-portal/images/ollama_web_cli.png)

8. Coordinator node container services

   ![Llama CLI](./llamad-portal/images/llamad_coordinator_docker.png)

9. Working node container services

   ![Llama CLI](./llamad-portal/images/llamad_worker_docker.png)