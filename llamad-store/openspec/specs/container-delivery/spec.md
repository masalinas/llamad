# container-delivery Specification

## Purpose

Defines containerized packaging, multi-CUDA Docker Hub image publishing, and profile-based Docker Compose deployment for Llamad coordinator, GPU node agent, and web portal hosts.

## Requirements

### Requirement: Self-contained parameterized server container image
The `llamad-server` repository SHALL provide a single parameterized `Dockerfile` that builds a self-contained CUDA container image containing the Python runtime, `llamad-server` package, and CUDA+RPC-enabled `llama-server` and `rpc-server` binaries compiled from a single pinned `llama.cpp` revision.

#### Scenario: Build CUDA 12.8 server image with default arguments
- **WHEN** an operator builds `llamad-server/Dockerfile` with `CUDA_VERSION=12.8.1`
- **THEN** the resulting image includes `llama-server` and `rpc-server` compiled with CUDA and RPC support for multi-architecture NVIDIA GPUs (including Blackwell `sm_120`) and sets `LLAMA_SERVER_BIN` and `RPC_SERVER_BIN` defaults pointing to the bundled binaries

#### Scenario: Build CUDA 12.4 server image for older host drivers
- **WHEN** an operator builds `llamad-server/Dockerfile` with `CUDA_VERSION=12.4.1` and matching legacy CUDA architecture list
- **THEN** the resulting image compiles `llama-server` and `rpc-server` from the same pinned `LLAMA_CPP_REF` and targets CUDA 12.4 runtime compatibility for hosts with older NVIDIA drivers

#### Scenario: Run coordinator or agent from the same image
- **WHEN** the container is started with the default command or `llamad coordinator`, OR started with `llamad agent`
- **THEN** the image launches the coordinator API server or the GPU node agent server respectively without requiring a separate image

### Requirement: Production portal container image with unbuffered SSE proxying
The `llamad-portal` repository SHALL provide a multi-stage `Dockerfile` that builds the React/Vite static bundle and serves it behind Nginx with SPA fallback routing and reverse proxying of `/api/*` to a configurable coordinator upstream without response buffering.

#### Scenario: Serve SPA routes and static assets
- **WHEN** a browser requests `/` or any client-side route on the portal container
- **THEN** Nginx serves the built portal application assets and falls back to `index.html` for unknown non-API paths

#### Scenario: Proxy REST API and SSE event streams without buffering
- **WHEN** the browser calls `/api/v1/events` or `/api/v1/deployments/{id}/logs` through the portal container
- **THEN** Nginx forwards the request to the configured `COORDINATOR_UPSTREAM` with HTTP/1.1 keep-alive and `proxy_buffering off` so Server-Sent Events stream in real time

### Requirement: Docker Hub publishing via local script and CI workflows
The delivery setup SHALL support publishing both `<namespace>/llamad-server` (tagged `:cuda12.8`, `:latest`, and `:cuda12.4`, plus version/SHA tags) and `<namespace>/llamad-portal` (tagged `:latest`, plus version/SHA tags) to Docker Hub via both a local publishing script and GitHub Actions workflows.

#### Scenario: Publish images locally with configurable namespace
- **WHEN** an operator runs `llamad-store/deploy/publish.sh` with `DOCKERHUB_NAMESPACE` configured and Docker Hub authentication active
- **THEN** the script builds and pushes both `<namespace>/llamad-server` CUDA variants and `<namespace>/llamad-portal` to Docker Hub

#### Scenario: Publish images automatically via GitHub Actions
- **WHEN** a release tag is pushed or the `docker-publish.yml` workflow is manually dispatched in `llamad-server` or `llamad-portal` with Docker Hub credentials configured
- **THEN** the workflow builds and pushes the repository's image tags to `<DOCKERHUB_USERNAME>/llamad-server` or `<DOCKERHUB_USERNAME>/llamad-portal`

### Requirement: Profile-based host-networked Docker Compose deployment
The `llamad-store/deploy/` directory SHALL provide a `compose.yaml` and `.env.example` using `network_mode: host` and Compose profiles (`coordinator` and `agent`) to deploy either a coordinator+portal host or a remote GPU worker host from the published Docker Hub images.

#### Scenario: Deploy a coordinator host with portal and GPU access
- **WHEN** an operator runs `docker compose --profile coordinator up -d` using a configured `.env`
- **THEN** Compose starts `llamad-coordinator` (with NVIDIA GPU reservation, persistent SQLite data volume, and read-only model directory mounts) and `llamad-portal` on host networking so dynamically allocated `llama-server` ports and the portal UI are immediately reachable

#### Scenario: Deploy a remote GPU worker node
- **WHEN** an operator runs `docker compose --profile agent up -d` on a worker host with `LLAMAD_SERVER_TAG` matching its NVIDIA driver generation
- **THEN** Compose starts only `llamad-agent` with NVIDIA GPU reservation on host networking, exposing the agent API and `rpc-server` port without starting the portal or coordinator
