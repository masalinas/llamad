# Proposal

## Why

The Llamad platform now spans three repositories (`llamad-store`, `llamad-backend`, and `llamad-portal`) with archived specifications, OpenAPI 3.1 contracts, FastAPI coordinator/agent services, and a React web portal. Producing a formal, reproducible English technical architecture document in PDF format inside `llamad-store/docs/` provides a single shareable engineering reference with cover page, clickable internal table of contents, and sidebar PDF bookmarks.

## What Changes

- Add a deterministic two-pass PDF generator script at `llamad-store/docs/generate_tech_pdf.py` (HTML5/CSS3 + inline SVG diagrams + headless Google Chrome + `pypdf` Document Outlines with `/UseOutlines` page mode).
- Generate `llamad-store/docs/doc-tech.html` and `llamad-store/docs/doc-tech.pdf` in English matching the visual layout and tooling of the reference technical manual (`poc-store-specs/store-specs/docs/doc-tech.pdf`).
- Cover the complete Llamad platform across 8 sections: Project Overview & Global Architecture, Project Folder Tree, OpenSpec Spec-Driven Governance, Backend Contracts & Persistence, Distributed GPU Telemetry / Deployment Lifecycle & SSE Flow, Web Control Plane Portal, Tech Stack & Dependencies Matrix, and Local Startup / Testing / PDF Regeneration Guide.

## Capabilities

### New Capabilities

<!-- None: documentation-only change (`skip_specs: true` in `.openspec.yaml`). -->

### Modified Capabilities

<!-- None: no spec-level runtime behavior changes. -->

## Impact

- **`llamad-store/docs/`**: adds `generate_tech_pdf.py`, `doc-tech.html`, and `doc-tech.pdf`.
- **No runtime code changes** in `llamad-backend` or `llamad-portal`.
