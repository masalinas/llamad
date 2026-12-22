# Proposal

## Why

Running the Llamad cluster currently requires manually installing Python/`uv`, Node.js, and compiling matching `llama.cpp` (`llama-server` and `rpc-server`) binaries on every coordinator and GPU worker host. Any version mismatch between coordinator and remote RPC nodes breaks distributed inference, and onboarding a new GPU node is slow and error-prone. Packaging both services as self-contained Docker images published to Docker Hub with a profile-based Docker Compose stack makes deployment repeatable and portable across heterogeneous NVIDIA GPU hosts.

## What Changes

- Add a parameterized, self-contained CUDA + `llama.cpp` + Python `Dockerfile` (plus `.dockerignore`) in `llamad-server/` supporting both `llamad coordinator` and `llamad agent` modes from a single image, with `ARG CUDA_VERSION` (targeting `:cuda12.8` / `:latest` and `:cuda12.4`) and a pinned `ARG LLAMA_CPP_REF` so `llama-server` and `rpc-server` always share the same RPC protocol version.
- Add a multi-stage Node -> Nginx `Dockerfile`, `nginx.conf.template` (with SPA routing and unbuffered `/api/*` SSE reverse proxying), and `.dockerignore` in `llamad-portal/`.
- Add GitHub Actions workflows (`.github/workflows/docker-publish.yml`) in both `llamad-server/` and `llamad-portal/` to build and publish images to Docker Hub (`<namespace>/llamad-server` and `<namespace>/llamad-portal`).
- Add a unified deployment bundle under `llamad-store/deploy/` containing:
  - `compose.yaml` using `network_mode: host` and Compose profiles (`coordinator` and `agent`) with NVIDIA GPU passthrough, SQLite persistence, and model directory mounts.
  - `.env.example` documenting all required and optional runtime variables (`DOCKERHUB_NAMESPACE`, `LLAMAD_SERVER_TAG`, `AGENT_TOKEN`, `OLLAMA_MODELS_DIR`, ports, etc.).
  - `publish.sh` for local Docker build and push to Docker Hub for both repositories.

## Capabilities

### New Capabilities
- `container-delivery`: Containerized image packaging, multi-CUDA Docker Hub publishing (local + CI), and profile-based Docker Compose deployment for Llamad coordinator, GPU node agent, and web portal hosts.

### Modified Capabilities
<!-- No existing capability requirements are changing. -->

## Impact

- **`llamad-server/`**: Adds `Dockerfile`, `.dockerignore`, and `.github/workflows/docker-publish.yml`. No runtime Python API or CLI contract changes.
- **`llamad-portal/`**: Adds `Dockerfile`, `nginx.conf.template`, `.dockerignore`, and `.github/workflows/docker-publish.yml`. No React application code changes (leverages existing relative `/api/*` client paths).
- **`llamad-store/deploy/`**: Adds `compose.yaml`, `.env.example`, and `publish.sh`.
- **Host prerequisites**: Target GPU hosts require Docker Engine, Docker Compose v2, and the NVIDIA Container Toolkit with drivers compatible with the selected image tag (`>= 570` for `:cuda12.8`, `>= 550` for `:cuda12.4`).
