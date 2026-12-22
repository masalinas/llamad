# Tasks

## 1. Server Container & Publishing (`llamad-server/`)

- [x] 1.1 Create `/home/simur/git/llamad/llamad-server/.dockerignore` excluding `.venv/`, `data/`, `.pytest_cache/`, `__pycache__/`, and local env files, and verify its entries match the repository layout.
- [x] 1.2 Create `/home/simur/git/llamad/llamad-server/Dockerfile` as a multi-stage self-contained CUDA build parameterized with `ARG CUDA_VERSION` (default `12.8.1`), `ARG CUDA_ARCHS` (default `75;80;86;89;90;120`), and pinned `ARG LLAMA_CPP_REF`, compiling `llama-server` and `rpc-server` with `-DGGML_CUDA=ON -DGGML_RPC=ON`, installing `llamad-server` via `uv`, setting `LLAMA_SERVER_BIN`, `RPC_SERVER_BIN`, `LD_LIBRARY_PATH`, `ENTRYPOINT ["llamad"]`, and `CMD ["coordinator"]`; verify Dockerfile syntax and structure.
- [x] 1.3 Create `/home/simur/git/llamad/llamad-server/.github/workflows/docker-publish.yml` to build and push `<DOCKERHUB_USERNAME>/llamad-server` with a matrix for `cuda12.8` (`:cuda12.8`, `:latest`, `:<tag>-cuda12.8`) and `cuda12.4` (`:cuda12.4`, `:<tag>-cuda12.4`) on `v*` tags and `workflow_dispatch`, using `secrets.DOCKERHUB_USERNAME` and `secrets.DOCKERHUB_TOKEN`, and verify valid YAML syntax.
- [x] 1.4 Update `/home/simur/git/llamad/llamad-server/README.md` with Docker build/run examples for both `coordinator` and `agent` modes and CUDA build arguments, and verify the documented commands match the Dockerfile.

## 2. Portal Container & Publishing (`llamad-portal/`)

- [x] 2.1 Create `/home/simur/git/llamad/llamad-portal/.dockerignore` excluding `node_modules/`, `dist/`, and local env files, and verify its entries match the repository layout.
- [x] 2.2 Create `/home/simur/git/llamad/llamad-portal/nginx.conf.template` (with `${PORTAL_PORT}` and `${COORDINATOR_UPSTREAM}`, SPA `try_files` fallback, and `/api/` reverse proxy configured with HTTP/1.1, `Connection ""`, `proxy_buffering off`, `proxy_cache off`, and `proxy_read_timeout 3600s`) and `/home/simur/git/llamad/llamad-portal/Dockerfile` (multi-stage `node:22-alpine` -> `nginx:1.27-alpine`). Verify by building the portal Docker image locally (`docker build`) and confirming Nginx starts and passes `nginx -t` with substituted env vars.
- [x] 2.3 Create `/home/simur/git/llamad/llamad-portal/.github/workflows/docker-publish.yml` to build and push `<DOCKERHUB_USERNAME>/llamad-portal` (`:latest` and `:<tag>`) on `v*` tags and `workflow_dispatch`, using `secrets.DOCKERHUB_USERNAME` and `secrets.DOCKERHUB_TOKEN`, and verify valid YAML syntax.
- [x] 2.4 Update `/home/simur/git/llamad/llamad-portal/README.md` with Docker build/run instructions and `PORTAL_PORT` / `COORDINATOR_UPSTREAM` configuration, and verify the documented commands match the Dockerfile.

## 3. Unified Docker Compose & Local Publisher (`llamad-store/deploy/`)

- [x] 3.1 Create `/home/simur/git/llamad/llamad-store/deploy/compose.yaml` using `network_mode: host` and profiles `coordinator` (`llamad-coordinator` + `llamad-portal`, GPU reservation, SQLite volume, read-only Ollama/GGUF model mounts) and `agent` (`llamad-agent` with `command: ["agent"]` and GPU reservation), parameterized by `DOCKERHUB_NAMESPACE`, `LLAMAD_SERVER_TAG`, and `LLAMAD_PORTAL_TAG`. Verify both profiles render cleanly with `docker compose --env-file .env.example --profile coordinator config` and `--profile agent config`.
- [x] 3.2 Create `/home/simur/git/llamad/llamad-store/deploy/.env.example` documenting `DOCKERHUB_NAMESPACE`, `LLAMAD_SERVER_TAG`, `LLAMAD_PORTAL_TAG`, `AGENT_TOKEN`, `OLLAMA_MODELS_DIR`, `GGUF_MODELS_DIRS`, `DATA_DIR`, `COORDINATOR_PORT`, `PORTAL_PORT`, `AGENT_PORT`, and `RPC_SERVER_PORT`, and verify all variables referenced in `compose.yaml` are present in `.env.example`.
- [x] 3.3 Create executable `/home/simur/git/llamad/llamad-store/deploy/publish.sh` to build and push `<DOCKERHUB_NAMESPACE>/llamad-server` (`:cuda12.8`, `:latest`, `:cuda12.4`) and `<DOCKERHUB_NAMESPACE>/llamad-portal` (`:latest`) locally with options (`--server-only`, `--portal-only`, `--no-push`, `--cuda-variants`, `--version`), and verify syntax with `bash -n` and `--help` output.
- [x] 3.4 Create `/home/simur/git/llamad/llamad-store/deploy/README.md` documenting Docker Hub setup, local `publish.sh` usage, GitHub Actions secrets, and host deployment steps (`--profile coordinator` and `--profile agent`), and verify all referenced file paths and env vars match the delivered files.

## 4. Integration Validation

- [x] 4.1 Validate all generated YAML files (`compose.yaml` and both `docker-publish.yml` workflows), verify `llamad-portal` container serves the SPA and proxies `/api/` headers correctly, and verify `llamad-server` tests (`uv run pytest -q`) and `llamad-portal` tests (`npm test`) remain green.
