# Design

## Context

See `proposal.md` for motivation and scope. The reference manual (`/home/simur/git/poc-store-specs/store-specs/docs/doc-tech.pdf`) establishes the target visual style and deterministic two-pass toolchain (`uv run --with pypdf python3 docs/generate_tech_pdf.py` invoking `/usr/bin/google-chrome` headless and `pypdf`).

## Goals / Non-Goals

**Goals:**
- Replicate the clean A4 technical publication style: white cover page with light-blue badge pill, two-tone title, executive summary box with blue left border, and 2-column metadata grid; dedicated Table of Contents page with exact page numbers and clickable internal anchors; navy section banners, dark `#0f172a` code/tree blocks, crisp inline SVG architecture/flow diagrams, dark-header tables, and light-blue callout boxes.
- Guarantee exact page numbers in the internal ToC via a deterministic 2-pass build (Pass 1 renders HTML -> Chrome PDF -> `pypdf` extracts heading page numbers; Pass 2 regenerates HTML with exact page numbers -> Chrome PDF -> `pypdf` injects hierarchical Document Outlines and sets `writer.page_mode = "/UseOutlines"` so the PDF viewer sidebar opens automatically).
- Write all content in clear, idiomatic technical English grounded in the actual files, endpoints, dependencies, and test counts of `llamad-store`, `llamad-backend`, and `llamad-portal`.

**Non-Goals:**
- Introducing LaTeX, Pandoc, or Node/Playwright dependencies (use only Python + `uv run --with pypdf` + installed `/usr/bin/google-chrome`).
- Modifying backend or frontend application code.

## Decisions

### 1. Deterministic Two-Pass HTML -> Headless Chrome -> `pypdf` Pipeline
- **Pass 1**: Render `doc-tech.html` (with placeholder page numbers) using `/usr/bin/google-chrome --headless --disable-gpu --no-pdf-header-footer --print-to-pdf=...`, then scan each page's text via `pypdf.PdfReader` to resolve the 1-based page number of every `H1` section and `H2` subsection.
- **Pass 2**: Rebuild `doc-tech.html` with resolved page numbers and `<a href="#sec-...">` internal links, re-render with Chrome headless, and post-process with `pypdf.PdfWriter` to attach nested `add_outline_item(...)` bookmarks for every section and subsection and set `writer.page_mode = "/UseOutlines"` so PDF viewers open the outline sidebar automatically.

### 2. Three Embedded Vector SVG Diagrams
1. **Figure 1.1**: Global Multi-Repo Architecture (`llamad-store` Source of Truth, `llamad-portal` React SPA + Vite Proxy, `llamad-coordinator` FastAPI + SQLite + `llama-server`, and Remote NVIDIA GPU Node `llamad-agent` + `rpc-server`).
2. **Figure 3.1**: OpenSpec 4-Phase Agentic Lifecycle (`/opsx-explore` -> `/opsx-propose` -> `/opsx-apply` -> `/opsx-archive`).
3. **Figure 5.1**: End-to-End Distributed Deployment & SSE Telemetry Pipeline (`NewDeploymentModal` -> `POST /deployments` -> `argv` spawn -> `/health` polling -> `ClusterEventHub` SSE -> Live UI).

## Risks / Trade-offs

- **Headless Chrome sandbox flags in restricted Linux environments** -> Pass `--headless=new --disable-gpu --no-sandbox --no-pdf-header-footer` when invoking `/usr/bin/google-chrome`.
- **Page drift between Pass 1 and Pass 2** -> Since placeholder numbers (`00`) and actual 1–2 digit page numbers occupy identical inline width in the fixed-height ToC page, page layout remains stable across both passes; the script verifies resolved page numbers match after Pass 2.
