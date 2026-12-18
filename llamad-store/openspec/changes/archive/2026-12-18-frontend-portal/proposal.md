# Proposal

## Why

Con el contrato REST/SSE (`contracts/openapi.yaml`) y el backend FastAPI (`llamad-backend`) ya implementados, se necesita el portal web interactivo (`llamad-portal`) que permita monitorizar en tiempo real las GPUs NVIDIA del clúster, controlar `rpc-server`, explorar modelos Ollama/GGUF, lanzar despliegues distribuidos de `llama-server` con reparto visual de tensor split (`-ts`) y gestionar presets reutilizables desde el navegador.

## What Changes

- Se crea la aplicación SPA en `/home/simur/git/llamad/llamad-portal` con **Vite + React + TypeScript + Tailwind CSS** (tema oscuro técnico) e iconos `lucide-react`.
- Se implementa la capa cliente REST (`/api/v1/*`) y SSE (`GET /api/v1/events`, logs de `rpc-server` y `llama-server`) tipada conforme a `contracts/openapi.yaml`, con manejo uniforme de errores (`ErrorEnvelope`).
- Se construyen las **4 vistas principales**:
  - **Nodos GPU**: tarjetas de nodos con barras de VRAM, temperatura, utilización en vivo, alta/borrado de nodos, control de `rpc-server` (`start`/`stop`/`restart`) y drawer de logs SSE.
  - **Despliegues**: tarjetas de instancias `llama-server` con estado en vivo (`starting`, `loading_model`, `running`, `stopped`, `error`), enlace/copiado de `endpointUrl`, drawer de logs SSE y acciones (`stop`/`restart`/`delete`).
  - **Modelos**: catálogo unificado Ollama + GGUF con rescan (`POST /api/v1/models/scan`) y acceso directo para lanzar un despliegue con el modelo seleccionado.
  - **Presets**: listado, creación, edición, borrado y carga rápida en el modal de despliegue.
- Se construye el modal progresivo **Nuevo Despliegue** con selector de modelo, reparto visual de `tensorSplit` (`-ts`) entre nodos activos, red/contexto, optimización desplegable (`-ngl`, `-fa`, `-ctk`, `-ctv`, `extraArgs`), vista previa del comando en vivo (`POST /api/v1/deployments/preview-command`) y botón para guardar como preset.

## Capabilities

### New Capabilities

- `cluster-web-portal`: Portal web React para operar el clúster GPU distribuido sobre `/api/v1/*` y SSE, incluyendo las 4 vistas principales (Nodos GPU, Despliegues, Modelos, Presets), el modal progresivo de despliegue con reparto visual de tensor split y vista previa de comando, y los visores de logs en tiempo real.

### Modified Capabilities

<!-- Ninguna: los contratos existentes `cluster-rest-api` y `gpu-node-agent` no cambian. -->

## Impact

- **Frontend (`llamad-portal/` en `/home/simur/git/llamad/llamad-portal`)**: nueva SPA Vite + React + TypeScript + Tailwind CSS con proxy `/api` en desarrollo hacia `http://localhost:8080` y `VITE_API_BASE_URL` configurable.
- **Store común (`llamad-store`)**: añade la especificación durable `cluster-web-portal`.
