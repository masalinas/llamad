# Proposal

## Why

The backend repository is currently named `llamad-backend`, which does not reflect the desired product naming for the coordinator/agent server component. Renaming it to `llamad-server` across all active repositories, package metadata, READMEs, and generated technical documentation establishes consistent naming before further development and distribution.

## What Changes

- Rename the backend repository directory from `/home/simur/git/llamad/llamad-backend` to `/home/simur/git/llamad/llamad-server`.
- Update the Python package name in `llamad-server/pyproject.toml` from `llamad-backend` to `llamad-server` and regenerate `uv.lock` and `.venv/` via `uv sync --extra dev`.
- Update `llamad-server/README.md` and `llamad-portal/README.md` to reference `llamad-server` instead of `llamad-backend`.
- Update all `llamad-backend` references in `llamad-store/docs/generate_tech_pdf.py` and regenerate `llamad-store/docs/doc-tech.html` and `llamad-store/docs/doc-tech.pdf`.
- Keep historical OpenSpec change records (`openspec/changes/archive/` and completed prior changes) untouched as an immutable historical record.
- Keep generic architectural wording ("coordinator backend") in `contracts/openapi.yaml` and `openspec/specs/*`, and keep the Python import package (`src/llamad`) and CLI entrypoints (`llamad`, `llamad-coordinator`, `llamad-agent`) unchanged.

## Capabilities

### New Capabilities
<!-- None: pure repository, package metadata, and documentation rename with no new system capabilities. -->

### Modified Capabilities
<!-- None: no spec-level behavioral requirements change (`skip_specs: true` is set in `.openspec.yaml`). -->

## Impact

- **`llamad-backend/` -> `llamad-server/`**: Directory rename; `pyproject.toml`, `uv.lock`, `.venv/`, and `README.md` updated. No changes to `src/llamad/` or `tests/`.
- **`llamad-portal/`**: `README.md` updated (2 references). No source or build configuration changes.
- **`llamad-store/`**: `docs/generate_tech_pdf.py` updated (16 references); `docs/doc-tech.html` and `docs/doc-tech.pdf` regenerated.
- **External / Manual**: Any IDE workspace definitions or external Git remotes pointing to `llamad-backend` will need to be updated to `llamad-server` outside this change.
