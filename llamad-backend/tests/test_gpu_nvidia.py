"""Unit tests for NVIDIA GPU telemetry collection and fallback behavior."""

from __future__ import annotations

import subprocess
from types import SimpleNamespace

from llamad.runtime import gpu_nvidia


def test_parse_nvidia_smi_csv():
    csv_out = (
        "0, NVIDIA RTX 4090, 24576, 12400, 12176, 58, 42\n"
        "1, NVIDIA A100-PCIE-40GB, 40960, 20000, 20960, 51, 35\n"
    )
    gpus = gpu_nvidia.parse_nvidia_smi_csv(csv_out)
    assert len(gpus) == 2
    assert gpus[0].name == "NVIDIA RTX 4090"
    assert gpus[0].vramTotalMb == 24576
    assert gpus[0].temperatureC == 58.0
    assert gpus[1].index == 1
    assert gpus[1].utilizationPct == 35.0


def test_collect_falls_back_to_nvidia_smi(monkeypatch):
    def boom():
        raise RuntimeError("nvml unavailable")

    def fake_run(*_args, **_kwargs):
        return SimpleNamespace(
            stdout="0, NVIDIA RTX 4090, 24576, 1000, 23576, 45, 10\n",
            returncode=0,
        )

    monkeypatch.setattr(gpu_nvidia, "_collect_via_pynvml", boom)
    monkeypatch.setattr(subprocess, "run", fake_run)

    gpus = gpu_nvidia.collect_nvidia_gpus()
    assert len(gpus) == 1
    assert gpus[0].vramUsedMb == 1000


def test_collect_degrades_gracefully_without_gpu(monkeypatch):
    def boom(*_args, **_kwargs):
        raise FileNotFoundError("no nvidia")

    monkeypatch.setattr(gpu_nvidia, "_collect_via_pynvml", boom)
    monkeypatch.setattr(gpu_nvidia, "_collect_via_nvidia_smi", boom)

    assert gpu_nvidia.collect_nvidia_gpus() == []
