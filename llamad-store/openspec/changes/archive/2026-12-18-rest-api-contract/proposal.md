# Proposal

## Why

La gestión de un clúster GPU distribuido con `rpc-server` y el despliegue de modelos LLM mediante `llama-server` requiere actualmente invocar comandos complejos por terminal con múltiples parámetros (`-m`, `--rpc`, `-ngl`, `-sm`, `-ts`, `-c`, `-fa`, `-ctk`, `-ctv`, `--host`, `--port`) y sin visibilidad centralizada de la telemetría de cada GPU. Definir primero un contrato REST común en el store compartido (`llamad-store`) permite desarrollar en paralelo el `frontend/` (React) y el `backend/` (coordinador + agente de nodos GPU) con una interfaz desacoplada y verificable.

## What Changes

- Se define el contrato REST v1 (`/api/v1`) y de eventos en tiempo real (SSE) entre el frontend React y el backend coordinador.
- Se cubren cinco áreas funcionales:
  - Inventario de nodos GPU, telemetría en vivo (VRAM total/usada/libre, temperatura, utilización) y ciclo de vida de `rpc-server` (`start`, `stop`, `restart`, logs).
  - Descubrimiento de modelos locales (resolución de manifests/blobs de Ollama y archivos `.gguf`).
  - Ciclo de vida de despliegues `llama-server` (lanzamiento, vista previa de comando, estado/salud, parada, reinicio y streaming de logs).
  - Gestión de presets/perfiles de despliegue reutilizables.
  - Canal SSE global para actualizaciones de telemetría y estados en el dashboard, junto con un formato uniforme de errores HTTP.

## Capabilities

### New Capabilities

- `cluster-rest-api`: Contrato HTTP/REST v1 (`/api/v1`) y SSE entre el frontend React y el backend coordinador para gestionar nodos GPU (`rpc-server` y telemetría), catálogo de modelos, despliegues de `llama-server` y presets.

### Modified Capabilities

<!-- Ninguna: es un proyecto nuevo sin specs previos en el store. -->

## Impact

- **Store común y ubicación del contrato**: `llamad-store` (`/home/simur/git/llamad/llamad-store`) actúa como fuente de verdad compartida entre `frontend/` y `backend/`. El contrato formal del API REST (p. ej. `openapi.yaml`) se guardará en `/home/simur/git/llamad/llamad-store/contracts/`.
- **Frontend (`frontend/`)**: consumirá `/api/v1/*` y los streams SSE para las 4 vistas principales (Nodos GPU, Despliegues, Modelos, Presets) y el formulario progresivo de despliegue con vista previa del comando y reparto visual de tensor split (`-ts`).
- **Backend (`backend/`)**: implementará el coordinador que expone `/api/v1/*`, gestiona procesos `llama-server`, descubre modelos Ollama/GGUF y se comunica con el agente en cada nodo GPU para telemetría y control de `rpc-server`.
- **Decisiones abiertas para siguientes fases**: elección del stack del backend/agente (Go, Node.js/TypeScript o Python/FastAPI) y detalle del protocolo interno coordinador-agente.
