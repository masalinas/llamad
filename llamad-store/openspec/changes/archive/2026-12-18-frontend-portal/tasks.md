# Tasks

## 1. Project Scaffolding, API Client & SSE Hooks (`llamad-portal/`)

- [x] 1.1 Initialize the Vite + React + TypeScript + Tailwind CSS v4 + `lucide-react` project in `/home/simur/git/llamad/llamad-portal` (with dev `/api` proxy to `http://localhost:8080`, Vitest, and React Testing Library) and verify `npm install` and `npm run build` succeed.
- [x] 1.2 Implement `src/api/types.ts` and `src/api/client.ts` aligned 1:1 with `contracts/openapi.yaml` (all `/api/v1/*` endpoints, `VITE_API_BASE_URL` support, and `ApiClientError` parsing `ErrorEnvelope`), and verify unit tests cover request/response handling and `409`/`502` error envelopes.
- [x] 1.3 Implement `src/hooks/useClusterEvents.ts` (`EventSource('/api/v1/events')` handling `node.metrics`, `node.rpc_status`, `deployment.status` with connection state) and `src/hooks/useLogStream.ts` (bounded 1000-line SSE log stream), and verify unit tests confirm live event dispatching and cleanup on unmount.

## 2. Shared UI Primitives, Navigation Shell & Log Drawer

- [x] 2.1 Implement dark technical theme styles (`src/index.css`), shared components (`StatusBadge`, `GpuBar`, `LogDrawer` with stdout/stderr highlighting and auto-scroll toggle), and the 4-view navigation shell in `src/App.tsx` with live SSE indicator and global error toasts, and verify component tests confirm view switching and SSE live state updates.

## 3. Core Cluster Views (Nodes, Deployments, Models, Presets)

- [x] 3.1 Implement `src/views/NodesView.tsx` and `src/components/RegisterNodeModal.tsx` (per-GPU VRAM/temp/utilization bars, node registration/deletion, `rpc-server` start/stop/restart actions, and `LogDrawer` trigger), and verify component tests cover node registration, RPC actions, and `AGENT_UNREACHABLE` error display.
- [x] 3.2 Implement `src/views/DeploymentsView.tsx` (deployment cards with status badge, config summary, endpoint URL copy action, stop/restart/delete controls, and `LogDrawer` trigger), and verify component tests cover lifecycle actions, endpoint copy, and log drawer rendering.
- [x] 3.3 Implement `src/views/ModelsView.tsx` (Ollama/GGUF catalog table with rescan trigger and quick-deploy button) and `src/views/PresetsView.tsx` + `src/components/PresetEditorModal.tsx` (preset CRUD and load-into-deployment action), and verify component tests cover model rescan and preset CRUD flows.

## 4. Progressive New Deployment Modal & Documentation

- [x] 4.1 Implement `src/components/NewDeploymentModal.tsx` (Model selector, Nodes + proportional `tensorSplit` sliders with normalize helper, Network & Context, collapsible Optimization & Memory, debounced `POST /api/v1/deployments/preview-command` preview, Save as Preset, and Launch with inline `PORT_IN_USE` error handling), and verify component tests cover tensor split sliders, command preview, and `409 PORT_IN_USE` handling.
- [x] 4.2 Document installation, environment variables (`VITE_API_BASE_URL`), development proxy, and build/test commands in `/home/simur/git/llamad/llamad-portal/README.md` and verify the documented commands work as written.

## 5. Build & End-to-End Verification

- [x] 5.1 Run `npm test` (Vitest suite) and `npm run build` (TypeScript type-check + Vite production bundle) in `/home/simur/git/llamad/llamad-portal` and verify all tests pass with zero TypeScript or build errors.
