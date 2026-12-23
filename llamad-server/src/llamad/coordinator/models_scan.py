"""Local LLM model discovery (Ollama manifests/blobs and standalone .gguf files)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from llamad.coordinator.errors import ApiError
from llamad.coordinator.gguf_meta import estimate_model_vram
from llamad.schemas import Model

_QUANT_RE = re.compile(r"(IQ[1-4]_[A-Z0-9_]+|Q[2-8]_[A-Z0-9_]+|F16|F32|BF16)", re.IGNORECASE)


def _detect_quantization(text: str) -> str | None:
    match = _QUANT_RE.search(text)
    return match.group(1).upper() if match else None


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


class ModelCatalog:
    """Discovers Ollama and GGUF models and enforces modelPath allowlist validation."""

    def __init__(self, ollama_models_dir: Path, gguf_dirs: list[Path]) -> None:
        self._ollama_dir = ollama_models_dir
        self._gguf_dirs = gguf_dirs
        self._cached: list[Model] = []

    def allowed_roots(self) -> list[Path]:
        roots = [self._ollama_dir.resolve()]
        roots.extend(d.resolve() for d in self._gguf_dirs)
        return roots

    def validate_model_path(self, model_path: str) -> Path:
        """Resolve model_path and verify it resides inside an allowed model root."""
        resolved = Path(model_path).resolve()
        if not any(_is_within(resolved, root) for root in self.allowed_roots()):
            raise ApiError(
                400,
                "MODEL_PATH_NOT_ALLOWED",
                f"Model path '{model_path}' is outside allowed model directories.",
                {"modelPath": model_path},
            )
        if not resolved.is_file():
            raise ApiError(
                400,
                "MODEL_NOT_FOUND",
                f"Model file '{model_path}' does not exist.",
                {"modelPath": model_path},
            )
        return resolved

    def scan(self) -> list[Model]:
        models: list[Model] = []
        models.extend(self._scan_ollama())
        models.extend(self._scan_gguf())
        models.sort(key=lambda m: (m.source, m.name))
        self._cached = models
        return list(self._cached)

    def list_models(self) -> list[Model]:
        if not self._cached:
            return self.scan()
        return list(self._cached)

    def _scan_ollama(self) -> list[Model]:
        manifests_root = self._ollama_dir / "manifests"
        blobs_root = self._ollama_dir / "blobs"
        if not manifests_root.is_dir() or not blobs_root.is_dir():
            return []

        discovered: list[Model] = []
        for manifest_file in manifests_root.rglob("*"):
            if not manifest_file.is_file():
                continue
            try:
                data = json.loads(manifest_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue

            layers = data.get("layers")
            if not isinstance(layers, list):
                continue

            model_layer = next(
                (
                    layer
                    for layer in layers
                    if isinstance(layer, dict)
                    and layer.get("mediaType") == "application/vnd.ollama.image.model"
                ),
                None,
            )
            if not model_layer:
                continue

            digest = model_layer.get("digest")
            if not isinstance(digest, str) or ":" not in digest:
                continue

            blob_filename = digest.replace(":", "-", 1)
            blob_path = (blobs_root / blob_filename).resolve()
            if not blob_path.is_file():
                continue

            # Manifest layout: manifests/<registry>/<namespace>/<model>/<tag>
            rel_parts = manifest_file.relative_to(manifests_root).parts
            if len(rel_parts) >= 2:
                model_name = f"{rel_parts[-2]}:{rel_parts[-1]}"
                if len(rel_parts) >= 3 and rel_parts[-3] != "library":
                    model_name = f"{rel_parts[-3]}/{model_name}"
            else:
                model_name = manifest_file.name

            size_bytes = int(model_layer.get("size") or blob_path.stat().st_size)
            estimated_vram_bytes, vram_estimate, gguf_meta = estimate_model_vram(
                blob_path, size_bytes
            )
            quantization = _detect_quantization(model_name)
            if quantization is None and gguf_meta is not None:
                quantization = gguf_meta.quantization
            short_id = blob_filename[:19]  # e.g. sha256-4824460d29f2
            discovered.append(
                Model(
                    id=short_id,
                    name=model_name,
                    source="ollama",
                    path=str(blob_path),
                    sizeBytes=size_bytes,
                    quantization=quantization,
                    estimatedVramBytes=estimated_vram_bytes,
                    vramEstimate=vram_estimate,
                )
            )
        return discovered

    def _scan_gguf(self) -> list[Model]:
        discovered: list[Model] = []
        seen_paths: set[Path] = set()
        for directory in self._gguf_dirs:
            if not directory.is_dir():
                continue
            for file_path in directory.rglob("*.gguf"):
                if not file_path.is_file():
                    continue
                resolved = file_path.resolve()
                if resolved in seen_paths:
                    continue
                seen_paths.add(resolved)
                digest = hashlib.sha256(str(resolved).encode("utf-8")).hexdigest()[:12]
                size_bytes = resolved.stat().st_size
                estimated_vram_bytes, vram_estimate, gguf_meta = estimate_model_vram(
                    resolved, size_bytes
                )
                quantization = _detect_quantization(resolved.name)
                if quantization is None and gguf_meta is not None:
                    quantization = gguf_meta.quantization
                discovered.append(
                    Model(
                        id=f"gguf-{digest}",
                        name=resolved.stem,
                        source="gguf",
                        path=str(resolved),
                        sizeBytes=size_bytes,
                        quantization=quantization,
                        estimatedVramBytes=estimated_vram_bytes,
                        vramEstimate=vram_estimate,
                    )
                )
        return discovered
