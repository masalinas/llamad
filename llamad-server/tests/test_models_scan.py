"""Unit tests for Ollama and GGUF model catalog discovery and path allowlist."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from llamad.coordinator.errors import ApiError
from llamad.coordinator.models_scan import ModelCatalog


def _pack_gguf_str(value: str) -> bytes:
    raw = value.encode("utf-8")
    return struct.pack("<Q", len(raw)) + raw


def _build_synthetic_gguf(kv_entries: list[tuple[str, int, bytes]]) -> bytes:
    out = bytearray(b"GGUF")
    out.extend(struct.pack("<IQQ", 3, 0, len(kv_entries)))
    for key, vtype, payload in kv_entries:
        out.extend(_pack_gguf_str(key))
        out.extend(struct.pack("<I", vtype))
        out.extend(payload)
    return bytes(out)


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
    assert ollama_model.vramEstimate.method == "heuristic"
    assert ollama_model.estimatedVramBytes > ollama_model.sizeBytes

    gguf_model = next(m for m in models if m.source == "gguf")
    assert gguf_model.name == "qwen2.5-32b-Q4_K_M"
    assert gguf_model.quantization == "Q4_K_M"
    assert gguf_model.vramEstimate.method == "heuristic"
    assert gguf_model.estimatedVramBytes > gguf_model.sizeBytes

    # Allowlist accepts files inside allowed dirs
    assert catalog.validate_model_path(str(blob_file)) == blob_file.resolve()
    assert catalog.validate_model_path(str(gguf_file)) == gguf_file.resolve()

    # Path traversal / outside file rejected with 400
    with pytest.raises(ApiError) as exc_info:
        catalog.validate_model_path(str(gguf_dir / ".." / "outside.gguf"))
    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "MODEL_PATH_NOT_ALLOWED"


def test_scan_reads_gguf_header_for_vram_and_quantization_fallback(tmp_path: Path):
    ollama_dir = tmp_path / "ollama"
    blobs_dir = ollama_dir / "blobs"
    manifest_dir = ollama_dir / "manifests" / "registry.ollama.ai" / "library" / "qwen3.6"
    blobs_dir.mkdir(parents=True)
    manifest_dir.mkdir(parents=True)

    gguf_header = _build_synthetic_gguf(
        [
            ("general.architecture", 8, _pack_gguf_str("qwen2")),
            ("general.file_type", 4, struct.pack("<I", 15)),  # Q4_K_M
            ("qwen2.block_count", 4, struct.pack("<I", 64)),
            ("qwen2.attention.head_count", 4, struct.pack("<I", 40)),
            ("qwen2.attention.head_count_kv", 4, struct.pack("<I", 8)),
            ("qwen2.embedding_length", 4, struct.pack("<I", 5120)),
        ]
    )

    digest = "sha256:83c54730a5fea8a095851111222233334444555566667777888899990000aaaa"
    blob_file = blobs_dir / digest.replace(":", "-")
    blob_file.write_bytes(gguf_header)

    manifest_file = manifest_dir / "27b"
    manifest_file.write_text(
        json.dumps(
            {
                "schemaVersion": 2,
                "layers": [
                    {
                        "mediaType": "application/vnd.ollama.image.model",
                        "digest": digest,
                        "size": 17_416_000_000,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    gguf_dir = tmp_path / "gguf"
    gguf_dir.mkdir()
    gguf_file = gguf_dir / "custom-model.gguf"
    gguf_file.write_bytes(gguf_header)

    catalog = ModelCatalog(ollama_models_dir=ollama_dir, gguf_dirs=[gguf_dir])
    models = catalog.scan()
    assert len(models) == 2

    ollama_model = next(m for m in models if m.source == "ollama")
    assert ollama_model.name == "qwen3.6:27b"
    assert ollama_model.quantization == "Q4_K_M"
    assert ollama_model.vramEstimate.method == "gguf"
    assert ollama_model.vramEstimate.contextSize == 8192
    assert ollama_model.vramEstimate.kvCacheType == "q8_0"
    assert ollama_model.estimatedVramBytes == (
        ollama_model.vramEstimate.weightsBytes
        + ollama_model.vramEstimate.kvCacheBytes
        + ollama_model.vramEstimate.overheadBytes
    )

    gguf_model = next(m for m in models if m.source == "gguf")
    assert gguf_model.quantization == "Q4_K_M"
    assert gguf_model.vramEstimate.method == "gguf"
