# Llamad Docker Deployment

Unified Docker Hub and Docker Compose deployment for coordinator hosts (`llamad-coordinator` + `llamad-portal`) and remote GPU worker hosts (`llamad-agent` + `rpc-server`).

## Host Prerequisites

- Docker Engine + Docker Compose v2
- NVIDIA Container Toolkit (on NVIDIA GPU hosts)
- NVIDIA driver compatible with the selected `llamad-server` image variant:
  - `cuda12.8` / `latest`: driver `>= 570` (native RTX 5090 `sm_120` + `sm_75..90`)
  - `cuda12.4`: driver `>= 550` (`sm_75..90` GPUs)

## Publishing Images to Docker Hub

### Option 1: Local script (`publish.sh`)

```bash
docker login
cd llamad-store/deploy
./publish.sh --namespace <youruser>
```

Useful options:
- `--auto`: auto-detects the host CUDA driver version and local GPU Compute Capability via `nvidia-smi` (no manual variant selection).
- `--version 0.1.0`: adds version tags (`:0.1.0`, `:0.1.0-cuda12.8`, `:0.1.0-cuda12.4`).
- `--cuda-variants cuda12.8`: builds/pushes only a specific CUDA variant.
- `--server-only` / `--portal-only`: restricts build/push to a single repository.
- `--no-push`: builds images locally without pushing to Docker Hub.

### Option 2: GitHub Actions (CI/CD)

Each repository includes `.github/workflows/docker-publish.yml` (`llamad-server` and `llamad-portal`). Configure the following repository secrets in both repos:
- `DOCKERHUB_USERNAME`
- `DOCKERHUB_TOKEN`

Workflows run automatically when pushing a `v*` tag or manually via **Run workflow** (`workflow_dispatch`).

## Deploying with Docker Compose

1. Copy the example environment file and configure your variables:

```bash
cd llamad-store/deploy
cp .env.example .env
# Edit DOCKERHUB_NAMESPACE, AGENT_TOKEN, and LLAMAD_SERVER_TAG
```

2. On the **coordinator host** (starts `llamad-coordinator` + `llamad-portal` with `network_mode: host`):

```bash
docker compose --profile coordinator pull
docker compose --profile coordinator up -d
```

3. On each **remote GPU worker host** (starts only `llamad-agent`, managing `rpc-server` on port `50052`):

```bash
docker compose --profile agent pull
docker compose --profile agent up -d
```

> **Note on additional GGUF models:** If you set `GGUF_MODELS_DIRS` in `.env`, also add the corresponding read-only bind mount (e.g. `- /path/to/gguf:/path/to/gguf:ro`) under `llamad-coordinator.volumes` in `compose.yaml`.
