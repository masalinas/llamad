# Design

## Context

See `proposal.md` for motivation and scope.

`llamad-portal` (`/home/simur/git/llamad/llamad-portal`) es la SPA web que consume el contrato `/api/v1/*` + SSE de `contracts/openapi.yaml`, servido por `llamad-backend` en `:8080`.

## Goals / Non-Goals

**Goals:**
- Construir una consola web oscura, limpia y responsiva con **Vite + React + TypeScript + Tailwind CSS + Lucide**.
- Alinear todos los tipos TypeScript y llamadas HTTP/SSE 1:1 con `contracts/openapi.yaml` y su `ErrorEnvelope`.
- Proveer actualización en vivo mediante `EventSource('/api/v1/events')` y visores de logs SSE con auto-scroll y cierre limpio al desmontar.
- Facilitar el reparto visual de `tensorSplit` (`-ts`) con sliders proporcionales y vista previa en vivo respaldada por `POST /api/v1/deployments/preview-command`.

**Non-Goals:**
- Chat de inferencia integrado contra el puerto de `llama-server` (`:8081`) en v1 — las tarjetas de despliegue muestran y copian `endpointUrl` junto con logs y controles de ciclo de vida.
- SSR, autenticación multiusuario o routing complejo multi-página.

## Decisions

### 1. Stack y estructura de carpetas en `llamad-portal/`

```text
  llamad-portal/
  +-- package.json
  +-- vite.config.ts           # Proxy /api -> http://localhost:8080 en dev
  +-- tsconfig.json
  +-- index.html
  +-- src/
      +-- main.tsx
      +-- index.css            # Tailwind CSS v4 + tema oscuro tecnico
      +-- App.tsx              # Shell sidebar + topbar + router por estado + toasts
      +-- api/
      |   +-- types.ts         # Tipos TS alineados 1:1 a contracts/openapi.yaml
      |   +-- client.ts        # Fetch wrapper tipado + ApiClientError (ErrorEnvelope)
      +-- hooks/
      |   +-- useClusterEvents.ts  # EventSource(/api/v1/events) con reconexion
      |   +-- useLogStream.ts      # EventSource para logs de rpc-server y llama-server
      +-- components/
      |   +-- StatusBadge.tsx
      |   +-- GpuBar.tsx
      |   +-- LogDrawer.tsx
      |   +-- NewDeploymentModal.tsx
      |   +-- RegisterNodeModal.tsx
      |   +-- PresetEditorModal.tsx
      +-- views/
          +-- NodesView.tsx
          +-- DeploymentsView.tsx
          +-- ModelsView.tsx
          +-- PresetsView.tsx
```

- **Motivo**: Vite + React + TypeScript es ligero, rápido y cero fricción para una consola interna SPA; Tailwind CSS v4 permite un tema oscuro técnico sin dependencias pesadas de UI.
- **Alternativa descartada**: Next.js (sobrecarga de SSR innecesaria) o MUI/AntD (más peso y rigidez visual).

### 2. Sincronización en tiempo real vía SSE (`EventSource`)

- **Estado global ligero en `App.tsx`**: Carga inicial con `Promise.all([listNodes(), listDeployments(), listModels(), listPresets()])` y suscripción a `GET /api/v1/events` con `useClusterEvents`:
  - `node.metrics` -> actualiza `status` y `gpus` del nodo afectado.
  - `node.rpc_status` -> actualiza `rpc` del nodo afectado.
  - `deployment.status` -> actualiza `status`, `pid` y `errorMessage` del despliegue afectado.
- **Indicador de conexión SSE** en la barra superior (`Live` / `Reconnecting`) para transparencia operativa.

### 3. Formulario progresivo de despliegue y sliders de `tensorSplit`

- Los nodos seleccionados en el modal mantienen pesos positivos (`tensorSplit`), con un botón auxiliar "Normalizar (suma = 1.00)" y ajuste fluido con sliders (`0.05`–`1.00`).
- Cada cambio en la configuración dispara un debounce (~300ms) a `POST /api/v1/deployments/preview-command` para mostrar exactamente el comando que ejecutará el backend (evitando divergencias entre frontend y backend).
- Errores de API (`PORT_IN_USE`, `MODEL_PATH_NOT_ALLOWED`, `AGENT_UNREACHABLE`) se renderizan de forma legible directamente en el modal o mediante toast global.

## Risks / Trade-offs

- **Desconexiones temporales del coordinador durante reinicios** -> `EventSource` reconecta automáticamente; al reconectar, el portal refresca el snapshot inicial (`nodes`, `deployments`) para evitar estado obsoleto.
- **Volumen alto de líneas en `LogDrawer`** -> Limitar el buffer en memoria del drawer a las últimas 1000 líneas y permitir pausar auto-scroll.
