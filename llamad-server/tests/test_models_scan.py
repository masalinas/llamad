"""Unit tests for Ollama and GGUF model catalog discovery and path allowlist."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from llamad.coordinator.errors import ApiError
from llamad.coordinator.models_scan import ModelCatalog


def test_scan_ollama_and_gguf_and_validate_allowlist(tmp_path: Path):
    ollama_dir = tmp_path / "ollama"
    blobs_dir = ollama_dir / "blobs"
    manifest_dir = ollama_dir / "manifests" / "registry.ollama.ai" / "library" / "llama3.3"
    blobs_dir.mkdir(parents=True)
    manifest_dir.mkdir(parents=True)

    digest = "sha256:4824460d29f2058aaf6e1118a63a7a197a09bed509f0e7d4e2efb1ee273b447d"
    blob_file = blobs_dir / digest.replace(":", "-")
    blob_file.write_bytes(b"fake-gguf-blob")

    manifest_file = manifest_dir / "70b-q4_K_M"
    manifest_file.write_text(
        json.dumps(
            {
                "schemaVersion": 2,
                "layers": [
                    {
                        "mediaType": "application/vnd.ollama.image.model",
                        "digest": digest,
                        "size": 42518020096,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    gguf_dir = tmp_path / "gguf"
    gguf_dir.mkdir()
    gguf_file = gguf_dir / "qwen2.5-32b-Q4_K_M.gguf"
    gguf_file.write_bytes(b"standalone-gguf")

    outside_file = tmp_path / "outside.gguf"
    outside_file.write_bytes(b"secret")

    catalog = ModelCatalog(ollama_models_dir=ollama_dir, gguf_dirs=[gguf_dir])
    models = catalog.scan()
    assert len(models) == 2

    ollama_model = next(m for m in models if m.source == "ollama")
    assert ollama_model.name == "llama3.3:70b-q4_K_M"
    assert ollama_model.quantization == "Q4_K_M"
    assert ollama_model.path == str(blob_file.resolve())

    gguf_model = next(m for m in models if m.source == "gguf")
    assert gguf_model.name == "qwen2.5-32b-Q4_K_M"
    assert gguf_model.quantization == "Q4_K_M"

    # Allowlist accepts files inside allowed dirs
    assert catalog.validate_model_path(str(blob_file)) == blob_file.resolve()
    assert catalog.validate_model_path(str(gguf_file)) == gguf_file.resolve()

    # Path traversal / outside file rejected with 400
    with pytest.raises(ApiError) as exc_info:
        catalog.validate_model_path(str(gguf_dir / ".." / "outside.gguf"))
    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "MODEL_PATH_NOT_ALLOWED"
