"""Unit tests for pure-Python GGUF v2/v3 header reader and VRAM estimator."""

from __future__ import annotations

import struct
from pathlib import Path

from llamad.coordinator.gguf_meta import (
    DEFAULT_CONTEXT_SIZE,
    DEFAULT_KV_CACHE_TYPE,
    estimate_model_vram,
    read_gguf_metadata,
)

# GGUF value type constants
_T_UINT32 = 4
_T_STRING = 8
_T_ARRAY = 9


def _pack_string(value: str) -> bytes:
    raw = value.encode("utf-8")
    return struct.pack("<Q", len(raw)) + raw


def build_synthetic_gguf(kv_entries: list[tuple[str, int, bytes]], version: int = 3) -> bytes:
    """Build a minimal valid GGUF binary header with the given KV entries."""
    out = bytearray()
    out.extend(b"GGUF")
    out.extend(struct.pack("<I", version))
    out.extend(struct.pack("<Q", 0))  # tensor_count
    out.extend(struct.pack("<Q", len(kv_entries)))
    for key, vtype, payload in kv_entries:
        out.extend(_pack_string(key))
        out.extend(struct.pack("<I", vtype))
        out.extend(payload)
    return bytes(out)


def _kv_u32(key: str, val: int) -> tuple[str, int, bytes]:
    return (key, _T_UINT32, struct.pack("<I", val))


def _kv_str(key: str, val: str) -> tuple[str, int, bytes]:
    return (key, _T_STRING, _pack_string(val))


def _kv_str_array(key: str, items: list[str]) -> tuple[str, int, bytes]:
    payload = struct.pack("<IQ", _T_STRING, len(items)) + b"".join(_pack_string(s) for s in items)
    return (key, _T_ARRAY, payload)


def _kv_u32_array(key: str, items: list[int]) -> tuple[str, int, bytes]:
    payload = struct.pack("<IQ", _T_UINT32, len(items)) + b"".join(
        struct.pack("<I", x) for x in items
    )
    return (key, _T_ARRAY, payload)


def test_gguf_gqa_vram_estimate_and_file_type(tmp_path: Path):
    # Llama 3.3 70B-like GQA header: 80 layers, 64 Q heads, 8 KV heads, 8192 embd (head_dim=128)
    gguf_bytes = build_synthetic_gguf(
        [
            _kv_str("general.architecture", "llama"),
            _kv_u32("general.file_type", 15),  # Q4_K_M
            _kv_str_array("tokenizer.ggml.tokens", ["<s>", "hello", "world"]),
            _kv_u32("llama.block_count", 80),
            _kv_u32("llama.attention.head_count", 64),
            _kv_u32("llama.attention.head_count_kv", 8),
            _kv_u32("llama.embedding_length", 8192),
        ]
    )
    model_file = tmp_path / "llama70b.gguf"
    model_file.write_bytes(gguf_bytes)

    size_bytes = 42_518_020_096
    total_vram, est, meta = estimate_model_vram(model_file, size_bytes)

    assert meta is not None
    assert meta.architecture == "llama"
    assert meta.quantization == "Q4_K_M"
    assert est.method == "gguf"
    assert est.contextSize == DEFAULT_CONTEXT_SIZE
    assert est.kvCacheType == DEFAULT_KV_CACHE_TYPE
    assert est.weightsBytes == size_bytes
    # 80 * 8 * (128 + 128) * 8192 * 1.0625 = 1,426,063,360
    assert est.kvCacheBytes == 1_426_063_360
    assert est.overheadBytes == int(1024**3 + 0.05 * size_bytes)
    assert total_vram == est.weightsBytes + est.kvCacheBytes + est.overheadBytes


def test_gguf_mha_defaults_kv_heads_to_head_count(tmp_path: Path):
    # MHA model omitting head_count_kv: 32 layers, 32 Q heads -> 32 KV heads, head_dim=128
    gguf_bytes = build_synthetic_gguf(
        [
            _kv_str("general.architecture", "llama"),
            _kv_u32("general.file_type", 7),  # Q8_0
            _kv_u32("llama.block_count", 32),
            _kv_u32("llama.attention.head_count", 32),
            _kv_u32("llama.embedding_length", 4096),
        ],
        version=2,
    )
    model_file = tmp_path / "mha7b.gguf"
    model_file.write_bytes(gguf_bytes)

    total_vram, est, meta = estimate_model_vram(model_file, 7_000_000_000)
    assert meta is not None
    assert meta.quantization == "Q8_0"
    assert est.method == "gguf"
    # 32 * 32 * 256 * 8192 * 1.0625 = 2,281,701,376
    assert est.kvCacheBytes == 2_281_701_376
    assert total_vram == 7_000_000_000 + est.kvCacheBytes + est.overheadBytes


def test_gguf_per_layer_kv_heads_array_and_explicit_key_value_length(tmp_path: Path):
    # Hybrid model where only half the layers have attention KV heads
    gguf_bytes = build_synthetic_gguf(
        [
            _kv_str("general.architecture", "nemotron"),
            _kv_u32("nemotron.block_count", 4),
            _kv_u32("nemotron.attention.head_count", 16),
            _kv_u32_array("nemotron.attention.head_count_kv", [0, 4, 0, 4]),
            _kv_u32("nemotron.attention.key_length", 128),
            _kv_u32("nemotron.attention.value_length", 64),
        ]
    )
    model_file = tmp_path / "hybrid.gguf"
    model_file.write_bytes(gguf_bytes)

    _, est, _ = estimate_model_vram(model_file, 10_000_000_000)
    assert est.method == "gguf"
    # sum([0, 4, 0, 4]) = 8; 8 * (128 + 64) * 8192 * 1.0625 = 13,369,344
    assert est.kvCacheBytes == 13_369_344


def test_non_gguf_and_corrupt_files_fall_back_to_heuristic(tmp_path: Path):
    fake_file = tmp_path / "not-gguf.bin"
    fake_file.write_bytes(b"not-a-gguf-header")

    assert read_gguf_metadata(fake_file) is None

    size_bytes = 20_000_000_000
    total_vram, est, meta = estimate_model_vram(fake_file, size_bytes)
    assert meta is None
    assert est.method == "heuristic"
    assert est.weightsBytes == size_bytes
    assert est.kvCacheBytes == int(0.10 * size_bytes)
    assert est.overheadBytes == int(1024**3 + 0.05 * size_bytes)
    assert total_vram == est.weightsBytes + est.kvCacheBytes + est.overheadBytes

    # Truncated GGUF magic header also falls back cleanly
    truncated = tmp_path / "truncated.gguf"
    truncated.write_bytes(b"GGUF\x03\x00\x00\x00")
    _, est_trunc, meta_trunc = estimate_model_vram(truncated, size_bytes)
    assert meta_trunc is None
    assert est_trunc.method == "heuristic"
