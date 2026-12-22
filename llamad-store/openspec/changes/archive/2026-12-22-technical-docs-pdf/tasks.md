# Tasks

## 1. Deterministic Two-Pass PDF Generator (`llamad-store/docs/`)

- [x] 1.1 Create `docs/generate_tech_pdf.py` implementing the A4 HTML5/CSS3 layout matching the reference `doc-tech.pdf` style (cover page with badge, two-tone title, executive summary box, 2-column metadata grid; clickable internal Table of Contents page; navy section banners; dark code/tree blocks; dark-header tables; light-blue callouts; running footer with page numbers) and three inline vector SVG diagrams (Global Multi-Repo Architecture, OpenSpec 4-Phase Lifecycle, and Distributed Deployment & SSE Pipeline) in English.
- [x] 1.2 Implement the two-pass Chrome headless + `pypdf` compilation pipeline in `docs/generate_tech_pdf.py` that resolves exact page numbers for every section/subsection in Pass 1, regenerates `docs/doc-tech.html` and `docs/doc-tech.pdf` in Pass 2, injects the full hierarchical PDF Document Outlines tree (`add_outline_item`), and sets `page_mode = "/UseOutlines"` so the PDF viewer sidebar opens automatically.

## 2. Generate & Verify Technical PDF

- [x] 2.1 Run `uv run --with pypdf python3 docs/generate_tech_pdf.py` in `/home/simur/git/llamad/llamad-store` to generate `docs/doc-tech.html` and `docs/doc-tech.pdf`, and verify with `pypdf` that the PDF has valid pages, non-empty hierarchical Document Outlines (`len(reader.outline) >= 8`), `/PageMode == '/UseOutlines'`, and exact ToC page number alignment.
- [x] 2.2 Visually inspect key rendered pages of `docs/doc-tech.pdf` (cover, Table of Contents, architecture SVG diagram, folder tree, and startup guide) using `read_file` to confirm clean A4 typography, zero clipped diagrams, and crisp formatting.
