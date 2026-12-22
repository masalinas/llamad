# Proposal

## Why

The Llamad platform repositories currently mix English (specs, OpenAPI schema descriptions, Dockerfiles, technical PDF) with Spanish (portal UI labels, READMEs, shell script output, `.env.example` placeholder, and a coordinator `PORT_IN_USE` error message). Standardizing all active code, UI, scripts, comments, contracts, and documentation to English ensures consistency for contributors, operators, and automated tooling across all three repositories.

## What Changes

- Translate all remaining Spanish strings in `llamad-server/`: `README.md`, `build.sh` log messages, and the `PORT_IN_USE` error message in `src/llamad/coordinator/deployments.py`.
- Translate the entire `llamad-portal/` frontend and docs to English: `index.html` (`lang="en"`), `README.md`, `src/App.tsx`, all 4 views (`NodesView`, `DeploymentsView`, `ModelsView`, `PresetsView`), all 4 modal/drawer components (`LogDrawer`, `NewDeploymentModal`, `PresetEditorModal`, `RegisterNodeModal`), and corresponding test assertions in `src/App.test.tsx` and `src/api/client.test.ts`.
- Translate all remaining Spanish text in active `llamad-store/` files: `contracts/openapi.yaml` error examples, `deploy/README.md`, `deploy/.env.example` (`DOCKERHUB_NAMESPACE` placeholder), and `docs/generate_tech_pdf.py` (then regenerate `docs/doc-tech.html` and `docs/doc-tech.pdf`).
- Add a permanent English-only convention in `llamad-store/openspec/config.yaml` (`context`) so future OpenSpec changes and generated artifacts default to English.
- Leave historical archived changes under `llamad-store/openspec/changes/archive/` untouched as immutable audit records.

## Capabilities

### New Capabilities
<!-- None — this is a language standardization change with skip_specs: true. -->

### Modified Capabilities
<!-- None — no behavioral or API contract requirements are changing (error codes and schemas remain identical). -->

## Impact

- **`llamad-server/`**: Updates `README.md`, `build.sh`, and one human-readable error message in `src/llamad/coordinator/deployments.py`. Error codes (`PORT_IN_USE`), endpoints, and schemas are unchanged.
- **`llamad-portal/`**: Updates HTML language attribute, all user-facing UI copy, `aria-label`s, toasts, docs, and Vitest test queries/assertions. No behavioral or API contract changes.
- **`llamad-store/`**: Updates OpenAPI example error strings, `deploy/README.md`, `deploy/.env.example`, `docs/generate_tech_pdf.py` (regenerating HTML/PDF), and `openspec/config.yaml`.
