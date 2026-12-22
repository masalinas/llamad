# Tasks

## 1. Rename Backend Repository & Refresh Python Package (`llamad-backend/` -> `llamad-server/`)

- [x] 1.1 Rename `/home/simur/git/llamad/llamad-backend` to `/home/simur/git/llamad/llamad-server` and verify the new directory exists while `/home/simur/git/llamad/llamad-backend` no longer exists.
- [x] 1.2 Update `name = "llamad-backend"` to `name = "llamad-server"` in `/home/simur/git/llamad/llamad-server/pyproject.toml` and update the heading `# llamad-backend` to `# llamad-server` in `/home/simur/git/llamad/llamad-server/README.md`, then verify neither file contains `llamad-backend`.
- [x] 1.3 Remove the stale `/home/simur/git/llamad/llamad-server/.venv`, run `uv sync --extra dev` in `/home/simur/git/llamad/llamad-server` to regenerate `uv.lock` (`name = "llamad-server"`) and `.venv/`, and verify `uv run pytest -q` passes and `uv.lock` has zero `llamad-backend` references.

## 2. Update Frontend Portal Documentation (`llamad-portal/`)

- [x] 2.1 Replace both `llamad-backend` references with `llamad-server` in `/home/simur/git/llamad/llamad-portal/README.md` and verify `grep -i llamad-backend /home/simur/git/llamad/llamad-portal/README.md` returns no matches.

## 3. Update & Regenerate Technical Documentation (`llamad-store/docs/`)

- [x] 3.1 Replace all `llamad-backend` references with `llamad-server` in `/home/simur/git/llamad/llamad-store/docs/generate_tech_pdf.py` and verify `grep -i llamad-backend docs/generate_tech_pdf.py` returns no matches.
- [x] 3.2 Run `uv run --with pypdf python3 docs/generate_tech_pdf.py` in `/home/simur/git/llamad/llamad-store` to regenerate `docs/doc-tech.html` and `docs/doc-tech.pdf`, and verify `docs/doc-tech.html` has zero `llamad-backend` references and `docs/doc-tech.pdf` extracts `llamad-server` with zero `llamad-backend` occurrences and valid Document Outlines (`len(reader.outline) >= 8`).

## 4. Cross-Repository Verification

- [x] 4.1 Run a workspace-wide grep for `llamad-backend` across `/home/simur/git/llamad/llamad-server`, `/home/simur/git/llamad/llamad-portal`, and `/home/simur/git/llamad/llamad-store` (excluding `openspec/changes/` historical records and build/cache dirs) and verify zero matches remain.
