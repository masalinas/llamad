# Tasks

## 1. Translate Server Repository (`llamad-server/`)

- [x] 1.1 Translate `/home/simur/git/llamad/llamad-server/src/llamad/coordinator/deployments.py` (`PORT_IN_USE` error message) and `/home/simur/git/llamad/llamad-server/build.sh` (`echo` output) to English, and verify `bash -n build.sh` and `uv run pytest -q` pass.
- [x] 1.2 Translate `/home/simur/git/llamad/llamad-server/README.md` completely to English (headings, descriptions, env tables, comments, and Docker examples) and verify zero Spanish strings remain in `llamad-server/`.

## 2. Translate Web Operator Portal (`llamad-portal/`)

- [x] 2.1 Update `/home/simur/git/llamad/llamad-portal/index.html` (`lang="en"`) and translate `/home/simur/git/llamad/llamad-portal/README.md` completely to English, verifying both files contain no Spanish text.
- [x] 2.2 Translate `/home/simur/git/llamad/llamad-portal/src/App.tsx` and all 4 views (`NodesView.tsx`, `DeploymentsView.tsx`, `ModelsView.tsx`, `PresetsView.tsx`) to English (navigation labels, headings, buttons, empty states, tooltips, and toast messages).
- [x] 2.3 Translate all 4 modal/drawer components (`LogDrawer.tsx`, `NewDeploymentModal.tsx`, `PresetEditorModal.tsx`, `RegisterNodeModal.tsx`) to English (form labels, placeholders, validation errors, `aria-label`s, and helper text).
- [x] 2.4 Update `/home/simur/git/llamad/llamad-portal/src/App.test.tsx` and `/home/simur/git/llamad/llamad-portal/src/api/client.test.ts` to match the English UI/error strings, and verify `npm test` and `npm run build` succeed cleanly.

## 3. Translate Store Repository & Regenerate PDF (`llamad-store/`)

- [x] 3.1 Translate the Spanish error examples in `/home/simur/git/llamad/llamad-store/contracts/openapi.yaml`, translate `/home/simur/git/llamad/llamad-store/deploy/README.md`, and replace the `tuusuario` placeholder in `/home/simur/git/llamad/llamad-store/deploy/.env.example` with `youruser`; verify `docker compose --env-file deploy/.env.example --profile coordinator config --quiet` and `uv --directory ../llamad-server run pytest -q` pass.
- [x] 3.2 Update `/home/simur/git/llamad/llamad-store/docs/generate_tech_pdf.py` (replace `<tuusuario>` with `<youruser>`), regenerate `docs/doc-tech.html` and `docs/doc-tech.pdf`, and verify `doc-tech.pdf` builds cleanly with zero Spanish placeholders.
- [x] 3.3 Add the English-only project convention under `context` in `/home/simur/git/llamad/llamad-store/openspec/config.yaml` and verify `openspec context --json` and `openspec validate --specs` succeed.

## 4. Cross-Repository Verification

- [x] 4.1 Run an automated Spanish-text scan across all active files in `llamad-server/`, `llamad-portal/`, and `llamad-store/` (excluding `openspec/changes/archive/` and build/lock artifacts) and confirm zero matches remain alongside green backend and frontend test suites.
