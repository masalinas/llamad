# llamad-portal

React + TypeScript + Vite + Tailwind CSS web portal for operating a distributed GPU cluster (`llama-server` + `rpc-server`) over the `llamad-server` REST/SSE contract (`/api/v1/*`).

## Requirements

- Node.js >= 20
- `llamad-server` running at `http://localhost:8080` (or configured via `VITE_API_BASE_URL`)

## Installation

```bash
npm install
```

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `VITE_API_BASE_URL` | *(empty — uses `/api` proxy in dev or same origin in prod)* | Base URL of the FastAPI coordinator (e.g. `http://192.168.1.10:8080`) |

## Development

The Vite dev server automatically proxies `/api/*` to `http://localhost:8080`:

```bash
npm run dev
```

## Tests & Production Build

```bash
npm test
npm run build
```

## Docker

The `Dockerfile` builds the static Vite bundle and serves it behind Nginx, reverse-proxying `/api/*` to the coordinator (with `proxy_buffering off` for SSE streams).

### Runtime Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `PORTAL_PORT` | `5173` | Nginx listen port |
| `COORDINATOR_UPSTREAM` | `http://127.0.0.1:8080` | FastAPI coordinator upstream URL |

### Building & Running

```bash
docker build -t <youruser>/llamad-portal:latest .

docker run --rm --network host \
  -e PORTAL_PORT=5173 \
  -e COORDINATOR_UPSTREAM=http://127.0.0.1:8080 \
  <youruser>/llamad-portal:latest
```

In particular:

```bash
# Local GPU Cluster UI Portal
docker run -d --name llamad-portal \
  --network host \
  -e PORTAL_PORT=5173 \
  -e COORDINATOR_UPSTREAM=http://127.0.0.1:8080 \
  liquidcomputingio/llamad-portal:1.12
```