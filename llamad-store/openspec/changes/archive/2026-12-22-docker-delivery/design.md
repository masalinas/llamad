# Design

## Context

See `proposal.md` for motivation and scope. The Llamad workspace spans three sibling repositories:

- `llamad-server/` — Python 3.11+ FastAPI application (`uv`, `pyproject.toml`) providing both `llamad-coordinator` (`llamad coordinator`, port 8080) and `llamad-agent` (`llamad agent`, port 9090). Spawns `llama-server` (dynamic ports such as 8081+) and `rpc-server` (port 50052) binaries configured via `LLAMA_SERVER_BIN` and `RPC_SERVER_BIN`, and reads NVIDIA GPU metrics via `pynvml`/`nvidia-smi`.
- `llamad-portal/` — React 19 / Vite 6 / Tailwind v4 SPA. `src/api/client.ts` defaults to relative `/api/...` paths when `VITE_API_BASE_URL` is unset, consuming REST endpoints and long-lived SSE streams (`/api/v1/events`, `/api/v1/deployments/{id}/logs`, `/api/v1/nodes/{id}/rpc/logs`).
- `llamad-store/` — Umbrella repository for OpenSpec artifacts, OpenAPI contracts, and documentation; will host the shared deployment bundle under `deploy/`.

Cluster hosts can have heterogeneous NVIDIA GPUs and driver versions (for example, an RTX 5090 Blackwell host running driver 580 alongside older RTX 30/40-series hosts running drivers 550+). Furthermore, `llama.cpp`'s RPC wire protocol is unversioned and requires `llama-server` and `rpc-server` to be compiled from the same `llama.cpp` revision.

## Goals / Non-Goals

**Goals:**
- Produce portable, self-contained Docker images for `llamad-server` and `llamad-portal` that run cleanly on NVIDIA Container Toolkit hosts without host-side Python, Node, or `llama.cpp` toolchains.
- Support heterogeneous NVIDIA drivers and GPU generations from a single parameterized `llamad-server/Dockerfile` pinned to one `LLAMA_CPP_REF`.
- Enable zero-config SSE streaming through `llamad-portal`'s Nginx reverse proxy.
- Provide both local (`publish.sh`) and CI (`.github/workflows/docker-publish.yml`) Docker Hub publishing paths.
- Deliver a single `llamad-store/deploy/compose.yaml` supporting both coordinator+portal hosts and agent-only worker hosts via Compose profiles.

**Non-Goals:**
- Supporting non-NVIDIA GPU backends (ROCm, Vulkan, Metal) or CPU-only inference images in this change (can be added as future image variants).
- Managing TLS certificates, reverse proxies external to the portal, or Kubernetes/Swarm manifests.
- Changing any Python API endpoints, CLI flags, or React frontend application logic.

## Decisions

1. **Single parameterized multi-stage `Dockerfile` for `llamad-server` (`ARG CUDA_VERSION`, `ARG CUDA_ARCHS`, `ARG LLAMA_CPP_REF`)**
   - *Design*:
     - **Stage 1 (`llama-builder`)**: `nvidia/cuda:${CUDA_VERSION}-devel-ubuntu22.04`. Clones `https://github.com/ggml-org/llama.cpp.git` at pinned `LLAMA_CPP_REF` and builds `llama-server` and `rpc-server` with `-DGGML_CUDA=ON -DGGML_RPC=ON -DCMAKE_CUDA_ARCHITECTURES=${CUDA_ARCHS} -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF`.
     - **Stage 2 (`runtime`)**: `nvidia/cuda:${CUDA_VERSION}-runtime-ubuntu22.04` with Python 3.11+, `uv` (or prebuilt `.venv`), `libgomp1`, `curl`, the compiled `llama-server`, `rpc-server`, and shared `.so` libraries installed under `/opt/llamad/bin` (with `LD_LIBRARY_PATH=/opt/llamad/bin`), and `LLAMA_SERVER_BIN=/opt/llamad/bin/llama-server`, `RPC_SERVER_BIN=/opt/llamad/bin/rpc-server`.
     - **Default entrypoint/cmd**: `ENTRYPOINT ["llamad"]`, `CMD ["coordinator"]` (overridden to `["agent"]` for worker containers).
     - **Two Docker Hub variants built from the same `LLAMA_CPP_REF`**:
       - `:cuda12.8` (also tagged `:latest`): `CUDA_VERSION=12.8.1`, `CUDA_ARCHS="75;80;86;89;90;120"` (native Blackwell RTX 5090 + Turing/Ampere/Ada/Hopper; requires driver `>= 570`).
       - `:cuda12.4`: `CUDA_VERSION=12.4.1`, `CUDA_ARCHS="75;80;86;89;90"` (compatible with older drivers `>= 550`).
   - *Rationale*: Guarantees `llama-server` and `rpc-server` always share the exact same `llama.cpp` RPC wire protocol while letting heterogeneous hosts select the CUDA tag matching their installed NVIDIA driver.
   - *Alternatives considered*:
     - Host-mounted `llama.cpp` binaries in a slim Python container — rejected because host-built C++ binaries suffer glibc/CUDA library mismatches across distributions and risk RPC protocol drift between nodes.
     - Separate `llamad-coordinator` and `llamad-agent` images — rejected because both share the same Python package and multi-GB CUDA runtime; a single image halves build time, storage, and Docker Hub bandwidth.

2. **Multi-stage Node -> Nginx `Dockerfile` for `llamad-portal` with `envsubst` template**
   - *Design*:
     - **Stage 1 (`builder`)**: `node:22-alpine`, runs `npm ci && npm run build` producing `/app/dist`.
     - **Stage 2 (`runtime`)**: `nginx:1.27-alpine`, copies `dist/` to `/usr/share/nginx/html` and `nginx.conf.template` to `/etc/nginx/templates/default.conf.template` (official Nginx entrypoint automatically runs `envsubst` at container startup).
     - `nginx.conf.template` uses `${PORTAL_PORT}` (default `5173` or `80`) and `${COORDINATOR_UPSTREAM}` (default `http://127.0.0.1:8080`). For `location /api/`: sets `proxy_http_version 1.1;`, `proxy_set_header Connection "";`, `proxy_buffering off;`, `proxy_cache off;`, `chunked_transfer_encoding on;`, and `proxy_read_timeout 3600s;` so SSE streams never stall or timeout prematurely.
   - *Rationale*: Keeps `llamad-portal` completely decoupled from coordinator host/port at build time while preserving real-time SSE updates.

3. **`network_mode: host` and Compose profiles in `llamad-store/deploy/compose.yaml`**
   - *Design*:
     - Services:
       - `llamad-coordinator` (`profiles: ["coordinator"]`, `network_mode: host`, `deploy.resources.reservations.devices` for NVIDIA GPUs, volumes for SQLite `${DATA_DIR:-./data}:/app/data` and models `${OLLAMA_MODELS_DIR:-/usr/share/ollama/.ollama/models}:/usr/share/ollama/.ollama/models:ro` plus optional GGUF mount).
       - `llamad-portal` (`profiles: ["coordinator"]`, `network_mode: host`, `depends_on: [llamad-coordinator]`, `PORTAL_PORT=${PORTAL_PORT:-5173}`, `COORDINATOR_UPSTREAM=http://127.0.0.1:${COORDINATOR_PORT:-8080}`).
       - `llamad-agent` (`profiles: ["agent"]`, `network_mode: host`, `command: ["agent"]`, NVIDIA GPU reservation, `AGENT_PORT`, `AGENT_TOKEN`, `RPC_SERVER_PORT`).
     - Image references parameterized via `${DOCKERHUB_NAMESPACE:?set DOCKERHUB_NAMESPACE in .env}/llamad-server:${LLAMAD_SERVER_TAG:-cuda12.8}` and `${DOCKERHUB_NAMESPACE}/llamad-portal:${LLAMAD_PORTAL_TAG:-latest}`.
   - *Rationale*: `llama-server` listens on user-chosen dynamic ports (`8081`, `8082`, ...), and RPC transfers gigabytes of model weights over `:50052`. Host networking avoids pre-publishing arbitrary port ranges and eliminates Docker bridge NAT overhead.

4. **Dual publishing paths: local `publish.sh` + per-repo GitHub Actions**
   - *Design*:
     - `llamad-store/deploy/publish.sh`: POSIX/bash script reading `DOCKERHUB_NAMESPACE`, `LLAMA_CPP_REF`, `VERSION_TAG` (optional), and flags (`--server-only`, `--portal-only`, `--no-push`, `--cuda-variants`) to build and push images locally.
     - `llamad-server/.github/workflows/docker-publish.yml`: Matrix build over `cuda12.8` (tags `:cuda12.8`, `:latest`, `:<tag>-cuda12.8`) and `cuda12.4` (tags `:cuda12.4`, `:<tag>-cuda12.4`) using `docker/login-action` and `docker/build-push-action` with GHA build cache, triggered on `v*` tags and `workflow_dispatch`.
     - `llamad-portal/.github/workflows/docker-publish.yml`: Builds and pushes `:latest` and `:<tag>` on `v*` tags and `workflow_dispatch`.
     - Both workflows read `secrets.DOCKERHUB_USERNAME` and `secrets.DOCKERHUB_TOKEN`.

## Risks / Trade-offs

- **[Risk] Long `llama.cpp` CUDA compilation time on GitHub Actions free runners (~15-25 min per CUDA variant, limited disk space)** → Mitigation: In `llamad-server`'s workflow, free runner disk space before building, restrict `llama.cpp` build targets to `--target llama-server rpc-server` (skipping tests/examples/tools), and enable `docker/build-push-action` cache (`type=gha`) so Python-only changes reuse the compiled `llama-builder` layer.
- **[Risk] Large CUDA server image (~3-5 GB)** → Mitigation: Use `nvidia/cuda:*-runtime-ubuntu22.04` (not `devel`) in the final stage, copy only `llama-server`, `rpc-server`, and required `.so` libraries from the builder stage, and clean apt/uv caches.
- **[Risk] `network_mode: host` is Linux-only and shares host port namespace** → Mitigation: Target hosts are Linux NVIDIA GPU servers; document configurable `PORTAL_PORT`, `COORDINATOR_PORT`, `AGENT_PORT`, and `RPC_SERVER_PORT` in `.env.example` to prevent port collisions.
- **[Risk] `LLAMA_CPP_REF` drift if unpinned (`master`)** → Mitigation: Pin `LLAMA_CPP_REF` to a specific `llama.cpp` release tag (e.g., a `bXXXX` tag) in `Dockerfile`, `publish.sh`, and CI so `:cuda12.8` and `:cuda12.4` always build identical RPC wire protocol versions.

## Migration Plan

1. Add `Dockerfile`, `.dockerignore`, and `.github/workflows/docker-publish.yml` to `llamad-server/`.
2. Add `Dockerfile`, `nginx.conf.template`, `.dockerignore`, and `.github/workflows/docker-publish.yml` to `llamad-portal/`.
3. Add `compose.yaml`, `.env.example`, and `publish.sh` to `llamad-store/deploy/`.
4. Validate `llamad-portal` image build, Nginx config syntax, `compose.yaml` (`docker compose config`), and `publish.sh` syntax (`bash -n`).
5. Operator sets `DOCKERHUB_USERNAME` / `DOCKERHUB_TOKEN` in GitHub repo secrets (or logs in with `docker login` locally), runs `publish.sh` or triggers CI, and deploys with `docker compose --profile coordinator up -d` / `--profile agent up -d`.
