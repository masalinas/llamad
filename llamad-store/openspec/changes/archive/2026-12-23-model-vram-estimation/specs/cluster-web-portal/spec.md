# Spec Delta

## MODIFIED Requirements

### Requirement: Models catalog and reusable presets management
The web portal SHALL display discovered Ollama and GGUF models—including on-disk `Size` and approximate runtime `Est. VRAM` in GB with a component breakdown tooltip—with a Rescan trigger (`POST /api/v1/models/scan`) and quick-deploy action, and SHALL provide full CRUD management for presets (`/api/v1/presets`) including loading any saved preset directly into the New Deployment modal.

#### Scenario: Display estimated VRAM column and breakdown tooltip in Models catalog
- **WHEN** the user opens the Models view and models are returned by `/api/v1/models`
- **THEN** each model row displays both its on-disk `Size` in GB and its approximate `Est. VRAM` in GB (for the default `8192` context / `q8_0` KV baseline), with a tooltip showing the `Weights + KV Cache + Overhead` breakdown and whether the estimate came from GGUF metadata or heuristic fallback

#### Scenario: Rescan models and prefill New Deployment modal
- **WHEN** the user clicks Rescan Models and then clicks Deploy on a discovered model
- **THEN** the portal refreshes the list via `POST /api/v1/models/scan` and opens the New Deployment modal prefilled with that model's `path`

#### Scenario: Load, edit, or delete a saved preset
- **WHEN** the user selects a preset to load into the New Deployment modal, edits it via `PUT /api/v1/presets/{id}`, or deletes it via `DELETE /api/v1/presets/{id}`
- **THEN** the portal applies the preset configuration to the form or persists the update/deletion and refreshes the presets list
