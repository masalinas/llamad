"""Pure-Python GGUF v2/v3 header reader and runtime VRAM estimator."""

from __future__ import annotations

import os
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from llamad.schemas import KvCacheType, ModelVramEstimate

GGUF_MAGIC = b"GGUF"
DEFAULT_CONTEXT_SIZE = 8192
DEFAULT_KV_CACHE_TYPE: KvCacheType = "q8_0"

# Bytes per KV element for each llama.cpp KV cache type
KV_BYTES_PER_ELEMENT: dict[KvCacheType, float] = {
    "f32": 4.0,
    "f16": 2.0,
    "bf16": 2.0,
    "q8_0": 34.0 / 32.0,  # 1.0625 bytes/elem
    "q5_1": 24.0 / 32.0,
    "q5_0": 22.0 / 32.0,
    "q4_1": 20.0 / 32.0,
    "q4_0": 18.0 / 32.0,
    "iq4_nl": 18.0 / 32.0,
}

# Standard llama.cpp GGUF general.file_type enum mapping
GGUF_FILE_TYPE_MAP: dict[int, str] = {
    0: "F32",
    1: "F16",
    2: "Q4_0",
    3: "Q4_1",
    7: "Q8_0",
    8: "Q5_0",
    9: "Q5_1",
    10: "Q2_K",
    11: "Q3_K_S",
    12: "Q3_K_M",
    13: "Q3_K_L",
    14: "Q4_K_S",
    15: "Q4_K_M",
    16: "Q5_K_S",
    17: "Q5_K_M",
    18: "Q6_K",
    19: "IQ2_XXS",
    20: "IQ2_XS",
    21: "Q2_K_S",
    22: "IQ3_XS",
    23: "IQ3_XXS",
    24: "IQ1_S",
    25: "IQ4_NL",
    26: "IQ3_S",
    27: "IQ3_M",
    28: "IQ2_S",
    29: "IQ2_M",
    30: "IQ4_XS",
    31: "IQ1_M",
    32: "BF16",
}

# GGUF value type codes -> struct format for fixed-size scalars
_SCALAR_FORMATS: dict[int, tuple[str, int]] = {
    0: ("<B", 1),   # UINT8
    1: ("<b", 1),   # INT8
    2: ("<H", 2),   # UINT16
    3: ("<h", 2),   # INT16
    4: ("<I", 4),   # UINT32
    5: ("<i", 4),   # INT32
    6: ("<f", 4),   # FLOAT32
    7: ("<?", 1),   # BOOL
    10: ("<Q", 8),  # UINT64
    11: ("<q", 8),  # INT64
    12: ("<d", 8),  # FLOAT64
}
_GGUF_TYPE_STRING = 8
_GGUF_TYPE_ARRAY = 9

_MAX_KV_COUNT = 10_000
_MAX_KEY_LEN = 512
_MAX_STRING_LEN = 64 * 1024 * 1024
_MAX_ARRAY_LEN = 2_000_000

_BASE_OVERHEAD_BYTES = 1024 ** 3  # 1 GiB CUDA context + compute graph baseline
_OVERHEAD_WEIGHT_RATIO = 0.05
_HEURISTIC_KV_RATIO = 0.10


@dataclass(frozen=True)
class GgufMetadata:
    """Extracted scalar/attention metadata from a GGUF v2/v3 header."""

    architecture: str | None = None
    file_type: int | None = None
    block_count: int | None = None
    head_count: int | None = None
    head_count_kv: int | list[int] | None = None
    embedding_length: int | None = None
    key_length: int | None = None
    value_length: int | None = None

    @property
    def quantization(self) -> str | None:
        if self.file_type is None:
            return None
        return GGUF_FILE_TYPE_MAP.get(self.file_type)


def _read_exact(f: BinaryIO, n: int) -> bytes:
    data = f.read(n)
    if len(data) != n:
        raise EOFError("Unexpected EOF while reading GGUF header")
    return data


def _read_u32(f: BinaryIO) -> int:
    return struct.unpack("<I", _read_exact(f, 4))[0]


def _read_u64(f: BinaryIO) -> int:
    return struct.unpack("<Q", _read_exact(f, 8))[0]


def _read_string(f: BinaryIO, max_len: int = _MAX_STRING_LEN) -> str:
    length = _read_u64(f)
    if length > max_len:
        raise ValueError(f"GGUF string length {length} exceeds limit {max_len}")
    raw = _read_exact(f, length)
    return raw.decode("utf-8", errors="replace")


def _skip_string(f: BinaryIO) -> None:
    length = _read_u64(f)
    if length > _MAX_STRING_LEN:
        raise ValueError(f"GGUF string length {length} exceeds limit")
    f.seek(length, os.SEEK_CUR)


def _skip_value(f: BinaryIO, value_type: int) -> None:
    if value_type in _SCALAR_FORMATS:
        _, size = _SCALAR_FORMATS[value_type]
        f.seek(size, os.SEEK_CUR)
        return
    if value_type == _GGUF_TYPE_STRING:
        _skip_string(f)
        return
    if value_type == _GGUF_TYPE_ARRAY:
        elem_type = _read_u32(f)
        count = _read_u64(f)
        if count > _MAX_ARRAY_LEN:
            raise ValueError(f"GGUF array length {count} exceeds limit")
        if elem_type in _SCALAR_FORMATS:
            _, size = _SCALAR_FORMATS[elem_type]
            f.seek(count * size, os.SEEK_CUR)
            return
        for _ in range(count):
            _skip_value(f, elem_type)
        return
    raise ValueError(f"Unknown GGUF value type: {value_type}")


def _read_value(f: BinaryIO, value_type: int) -> object:
    if value_type in _SCALAR_FORMATS:
        fmt, size = _SCALAR_FORMATS[value_type]
        return struct.unpack(fmt, _read_exact(f, size))[0]
    if value_type == _GGUF_TYPE_STRING:
        return _read_string(f)
    if value_type == _GGUF_TYPE_ARRAY:
        elem_type = _read_u32(f)
        count = _read_u64(f)
        if count > _MAX_ARRAY_LEN:
            raise ValueError(f"GGUF array length {count} exceeds limit")
        return [_read_value(f, elem_type) for _ in range(count)]
    raise ValueError(f"Unknown GGUF value type: {value_type}")


_WANTED_SUFFIXES = (
    ".block_count",
    ".attention.head_count",
    ".attention.head_count_kv",
    ".embedding_length",
    ".attention.key_length",
    ".attention.value_length",
)


def _is_wanted_key(key: str) -> bool:
    if key in ("general.architecture", "general.file_type"):
        return True
    return key.endswith(_WANTED_SUFFIXES)


def read_gguf_metadata(path: Path) -> GgufMetadata | None:
    """Read selected architecture metadata from a GGUF v2/v3 file header.

    Returns ``None`` if the file is not a readable GGUF v2/v3 binary.
    """
    try:
        with path.open("rb") as f:
            magic = f.read(4)
            if magic != GGUF_MAGIC:
                return None
            version = _read_u32(f)
            if version not in (2, 3):
                return None
            _tensor_count = _read_u64(f)
            kv_count = _read_u64(f)
            if kv_count > _MAX_KV_COUNT:
                return None

            raw_values: dict[str, object] = {}
            for _ in range(kv_count):
                key = _read_string(f, max_len=_MAX_KEY_LEN)
                value_type = _read_u32(f)
                if _is_wanted_key(key):
                    # Guard against reading huge arrays for unexpected keys
                    if value_type == _GGUF_TYPE_ARRAY and not key.endswith(".attention.head_count_kv"):
                        _skip_value(f, value_type)
                    else:
                        raw_values[key] = _read_value(f, value_type)
                else:
                    _skip_value(f, value_type)
    except (OSError, EOFError, ValueError, struct.error):
        return None

    arch_val = raw_values.get("general.architecture")
    arch = arch_val if isinstance(arch_val, str) and arch_val else None

    file_type_val = raw_values.get("general.file_type")
    file_type = int(file_type_val) if isinstance(file_type_val, int) and not isinstance(file_type_val, bool) else None

    def _get_int(suffix: str) -> int | None:
        if not arch:
            return None
        val = raw_values.get(f"{arch}{suffix}")
        if isinstance(val, int) and not isinstance(val, bool) and val > 0:
            return val
        return None

    head_count_kv: int | list[int] | None = None
    if arch:
        raw_kv = raw_values.get(f"{arch}.attention.head_count_kv")
        if isinstance(raw_kv, int) and not isinstance(raw_kv, bool) and raw_kv > 0:
            head_count_kv = raw_kv
        elif isinstance(raw_kv, list) and all(isinstance(x, int) and not isinstance(x, bool) and x >= 0 for x in raw_kv):
            head_count_kv = [int(x) for x in raw_kv]

    return GgufMetadata(
        architecture=arch,
        file_type=file_type,
        block_count=_get_int(".block_count"),
        head_count=_get_int(".attention.head_count"),
        head_count_kv=head_count_kv,
        embedding_length=_get_int(".embedding_length"),
        key_length=_get_int(".attention.key_length"),
        value_length=_get_int(".attention.value_length"),
    )


def estimate_model_vram(
    path: Path,
    size_bytes: int,
    *,
    context_size: int = DEFAULT_CONTEXT_SIZE,
    kv_cache_type: KvCacheType = DEFAULT_KV_CACHE_TYPE,
) -> tuple[int, ModelVramEstimate, GgufMetadata | None]:
    """Estimate runtime VRAM (weights + KV cache + overhead) for a local model file.

    Returns ``(estimated_vram_bytes, vram_estimate, gguf_metadata)``.
    """
    weights_bytes = max(0, int(size_bytes))
    overhead_bytes = int(_BASE_OVERHEAD_BYTES + _OVERHEAD_WEIGHT_RATIO * weights_bytes)
    meta = read_gguf_metadata(path)

    if meta is not None and meta.block_count and meta.head_count:
        head_dim_k = meta.key_length
        if head_dim_k is None and meta.embedding_length and meta.embedding_length >= meta.head_count:
            head_dim_k = meta.embedding_length // meta.head_count
        head_dim_v = meta.value_length or head_dim_k

        if head_dim_k and head_dim_v:
            bytes_per_elem = KV_BYTES_PER_ELEMENT[kv_cache_type]
            if isinstance(meta.head_count_kv, list):
                total_kv_heads = sum(meta.head_count_kv)
            else:
                kv_heads_per_layer = meta.head_count_kv or meta.head_count
                total_kv_heads = meta.block_count * kv_heads_per_layer

            kv_cache_bytes = int(
                total_kv_heads * (head_dim_k + head_dim_v) * context_size * bytes_per_elem
            )
            total_bytes = weights_bytes + kv_cache_bytes + overhead_bytes
            estimate = ModelVramEstimate(
                weightsBytes=weights_bytes,
                kvCacheBytes=kv_cache_bytes,
                overheadBytes=overhead_bytes,
                contextSize=context_size,
                kvCacheType=kv_cache_type,
                method="gguf",
            )
            return total_bytes, estimate, meta

    kv_cache_bytes = int(_HEURISTIC_KV_RATIO * weights_bytes)
    total_bytes = weights_bytes + kv_cache_bytes + overhead_bytes
    estimate = ModelVramEstimate(
        weightsBytes=weights_bytes,
        kvCacheBytes=kv_cache_bytes,
        overheadBytes=overhead_bytes,
        contextSize=context_size,
        kvCacheType=kv_cache_type,
        method="heuristic",
    )
    return total_bytes, estimate, meta
