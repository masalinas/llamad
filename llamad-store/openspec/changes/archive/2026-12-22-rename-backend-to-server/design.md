# Design

## Context

See `proposal.md` for motivation and scope. The Llamad workspace spans three sibling directories under `/home/simur/git/llamad/`:

- `llamad-backend/` — Python/FastAPI coordinator and GPU node agent (`src/llamad`, managed by `uv` with `.venv/` and `uv.lock`)
- `llamad-portal/` — React/Vite web frontend
- `llamad-store/` — OpenSpec planning home, OpenAPI contract (`contracts/openapi.yaml`), and deterministic technical documentation generator (`docs/generate_tech_pdf.py` -> `docs/doc-tech.html` and `docs/doc-tech.pdf`)

None of the Python source/test files or React source files contain the string `llamad-backend`; all live references are in directory naming, `pyproject.toml`, `uv.lock`, READMEs, and `docs/`.

## Goals / Non-Goals

**Goals:**
- Execute the directory rename, metadata updates, and generated artifact refreshes in a safe order so `.venv`, `uv.lock`, and `doc-tech.pdf` remain valid and reproducible.
- Verify zero remaining `llamad-backend` references across active code, metadata, READMEs, and generated documentation (excluding immutable historical OpenSpec change logs).

**Non-Goals:**
- Renaming the Python import package (`llamad`) or CLI entrypoints (`llamad`, `llamad-coordinator`, `llamad-agent`).
- Rewriting historical OpenSpec changes under `openspec/changes/archive/` or completed prior changes (`openspec/changes/technical-docs-pdf/`).
- Replacing generic architectural terms ("coordinator backend") in `contracts/openapi.yaml` or `openspec/specs/*`.
- Modifying external Git remote URLs or IDE workspace settings outside the filesystem.

## Decisions

1. **Rename the directory before regenerating `uv.lock` and `.venv/`**
   - *Rationale*: Python virtual environments embed absolute paths in entry-point scripts and `pyvenv.cfg`. Moving `llamad-backend/` to `llamad-server/` first, updating `pyproject.toml`, and then recreating `.venv/` with `uv sync --extra dev` (after removing the stale `.venv/` if needed) guarantees clean shebangs and an accurate `uv.lock` (`name = "llamad-server"`).
   - *Alternative considered*: Editing `uv.lock` by hand and keeping the old `.venv/`. Rejected because manual lockfile edits are error-prone and the moved `.venv` scripts would point to the deleted `llamad-backend` path.

2. **Regenerate `doc-tech.html` and `doc-tech.pdf` from `docs/generate_tech_pdf.py`**
   - *Rationale*: `doc-tech.html` and `doc-tech.pdf` are compiled outputs of `docs/generate_tech_pdf.py`. Updating all 16 `llamad-backend` references in `generate_tech_pdf.py` and re-running `uv run --with pypdf python3 docs/generate_tech_pdf.py` keeps the HTML, PDF text, Table of Contents, and PDF Document Outlines synchronized.
   - *Alternative considered*: Editing `doc-tech.html` directly. Rejected because it would diverge from the generator script and leave `doc-tech.pdf` stale.

3. **Keep historical OpenSpec change artifacts immutable (Option A)**
   - *Rationale*: Archived and completed change folders (`openspec/changes/archive/*`, `openspec/changes/technical-docs-pdf/`) document what existed when those changes were executed. Leaving them untouched preserves audit history.
   - *Alternative considered*: Global search-and-replace across `openspec/changes/`. Rejected per user confirmation of Option A.

## Risks / Trade-offs

- **[Risk] Active workspace path invalidation after `mv llamad-backend llamad-server`** -> Run verification commands using the new `/home/simur/git/llamad/llamad-server` path; remind the user to update any editor workspace folders or Git remotes referencing `llamad-backend`.
- **[Risk] Sandbox restrictions on moving a sibling workspace directory or running headless Chrome for PDF generation** -> During apply, if moving `/home/simur/git/llamad/llamad-backend` or invoking Chrome headless hits sandbox limits, handle cleanly or report clearly to the user.
- **[Risk] Visual similarity between `llamad-server` (FastAPI repo) and `llama-server` (llama.cpp binary)** -> Keep existing inline backtick formatting and contextual descriptions ("FastAPI coordinator/agent" vs "`llama-server` binary") intact in READMEs and technical docs.

## Migration Plan

1. Rename `/home/simur/git/llamad/llamad-backend` to `/home/simur/git/llamad/llamad-server`.
2. Update `llamad-server/pyproject.toml` and `llamad-server/README.md`.
3. Remove stale `llamad-server/.venv`, run `uv sync --extra dev`, and verify `uv run pytest -q` passes.
4. Update `llamad-portal/README.md`.
5. Update `llamad-store/docs/generate_tech_pdf.py` and regenerate `docs/doc-tech.html` and `docs/doc-tech.pdf`.
6. Run a final grep across `llamad-server`, `llamad-portal`, and `llamad-store` (excluding `openspec/changes/`) to confirm zero `llamad-backend` references remain.
