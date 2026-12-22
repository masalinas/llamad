# Design

## Context

See `proposal.md` for motivation and scope. A repository-wide scan identified all remaining Spanish text across the three active repositories:

- `llamad-server/`: `README.md`, `build.sh` (2 `echo` lines), and `src/llamad/coordinator/deployments.py` (the `PORT_IN_USE` message).
- `llamad-portal/`: `index.html` (`lang="es"`), `README.md`, `src/App.tsx`, all 4 views (`NodesView.tsx`, `DeploymentsView.tsx`, `ModelsView.tsx`, `PresetsView.tsx`), all 4 modal/drawer components (`LogDrawer.tsx`, `NewDeploymentModal.tsx`, `PresetEditorModal.tsx`, `RegisterNodeModal.tsx`), and the Vitest suites (`src/App.test.tsx`, `src/api/client.test.ts`).
- `llamad-store/`: `contracts/openapi.yaml` (3 Spanish error example strings), `deploy/README.md`, `deploy/.env.example` (`tuusuario`), `docs/generate_tech_pdf.py` (`<tuusuario>`), and `openspec/config.yaml`.

All 4 master specs in `llamad-store/openspec/specs/` and all Dockerfiles/workflows/Compose definitions are already in English.

## Goals / Non-Goals

**Goals:**
- Standardize every active user-facing string, log message, comment, README, OpenAPI example, placeholder, and test assertion across all three repositories to clear, idiomatic English.
- Preserve all API routes, JSON field names, error codes (`PORT_IN_USE`, `AGENT_UNREACHABLE`, etc.), CSS classes, and functional behavior without regression.
- Encode an English-only project convention in `llamad-store/openspec/config.yaml` (`context`) so future OpenSpec changes default to English.
- Verify zero remaining Spanish text across active files via an automated scan and green test/build suites.

**Non-Goals:**
- Adding an i18n/localization framework (`react-i18next`, etc.) — the portal is intentionally single-language English.
- Rewriting historical archived changes under `llamad-store/openspec/changes/archive/`.
- Renaming hostnames in sample data/examples (e.g., `ameno.edv.uniovi.es`).

## Decisions

1. **Direct in-place English translation (no i18n library)**
   - *Rationale*: The requirement is English-only across all repositories; introducing an i18n runtime would add unnecessary dependencies and complexity.
   - *Alternative considered*: Adding `i18next` with an `en` locale bundle. Rejected as over-engineering for a single-language operator console.

2. **Keep API error codes and contract structure unchanged**
   - *Rationale*: Only human-readable `error.message` strings (e.g., `PORT_IN_USE` in `deployments.py` and `contracts/openapi.yaml`) change from Spanish to English (`"Port {port} is already in use by another active deployment."`). Error codes, HTTP statuses, and field names remain 100% compatible.

3. **Keep `openspec/changes/archive/` immutable and enforce English going forward via `openspec/config.yaml`**
   - *Rationale*: Preserves historical audit records while ensuring future OpenSpec proposals, designs, specs, and implementations automatically follow the English-only rule.

## Risks / Trade-offs

- **[Risk] Vitest UI tests in `llamad-portal/src/App.test.tsx` query elements by Spanish text/labels (e.g., `/Despliegues/i`, `Nuevo despliegue`)** → Mitigation: Update `src/App.test.tsx` and `src/api/client.test.ts` in lockstep with the UI components and verify `npm test` and `npm run build` pass.
- **[Risk] Missing subtle Spanish strings (tooltips, `aria-label`, placeholders, empty states)** → Mitigation: Run a final automated regex scan across all three repositories (excluding `openspec/changes/archive/` and build/lock artifacts) to confirm zero Spanish matches remain.

## Migration Plan

1. Translate `llamad-server/` files and verify `uv run pytest -q` and `bash -n build.sh`.
2. Translate `llamad-portal/` HTML, README, views, components, and tests, and verify `npm test` and `npm run build`.
3. Translate `llamad-store/` active files (`contracts/openapi.yaml`, `deploy/README.md`, `deploy/.env.example`, `docs/generate_tech_pdf.py`), regenerate `docs/doc-tech.html` and `docs/doc-tech.pdf`, and add the English-only `context` rule in `openspec/config.yaml`.
4. Run a cross-repository Spanish audit scan and `openspec validate --specs`.
