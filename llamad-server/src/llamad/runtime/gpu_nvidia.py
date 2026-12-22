"""NVIDIA Linux GPU telemetry collector (pynvml with nvidia-smi CSV fallback)."""

from __future__ import annotations

import csv
import io
import subprocess

from llamad.schemas import GpuTelemetry


def _collect_via_pynvml() -> list[GpuTelemetry]:
    import pynvml  # type: ignore[import-untyped]

    pynvml.nvmlInit()
    try:
        count = pynvml.nvmlDeviceGetCount()
        gpus: list[GpuTelemetry] = []
        for idx in range(count):
            handle = pynvml.nvmlDeviceGetHandleByIndex(idx)
            raw_name = pynvml.nvmlDeviceGetName(handle)
            name = raw_name.decode("utf-8", errors="replace") if isinstance(raw_name, bytes) else str(raw_name)
            mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
            temp = float(pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU))
            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
            gpus.append(
                GpuTelemetry(
                    index=idx,
                    name=name,
                    vramTotalMb=int(mem.total // (1024 * 1024)),
                    vramUsedMb=int(mem.used // (1024 * 1024)),
                    vramFreeMb=int(mem.free // (1024 * 1024)),
                    temperatureC=temp,
                    utilizationPct=float(util.gpu),
                )
            )
        return gpus
    finally:
        try:
            pynvml.nvmlShutdown()
        except Exception:
            pass


def parse_nvidia_smi_csv(output: str) -> list[GpuTelemetry]:
    """Parse CSV output from `nvidia-smi --query-gpu=... --format=csv,noheader,nounits`."""
    gpus: list[GpuTelemetry] = []
    reader = csv.reader(io.StringIO(output.strip()))
    for row in reader:
        if len(row) < 7:
            continue
        cells = [c.strip() for c in row]
        gpus.append(
            GpuTelemetry(
                index=int(cells[0]),
                name=cells[1],
                vramTotalMb=int(float(cells[2])),
                vramUsedMb=int(float(cells[3])),
                vramFreeMb=int(float(cells[4])),
                temperatureC=float(cells[5]),
                utilizationPct=float(cells[6]),
            )
        )
    return gpus


def _collect_via_nvidia_smi() -> list[GpuTelemetry]:
    proc = subprocess.run(
        [
            "nvidia-smi",
            "--query-gpu=index,name,memory.total,memory.used,memory.free,temperature.gpu,utilization.gpu",
            "--format=csv,noheader,nounits",
        ],
        capture_output=True,
        text=True,
        timeout=3.0,
        check=True,
    )
    return parse_nvidia_smi_csv(proc.stdout)


def collect_nvidia_gpus() -> list[GpuTelemetry]:
    """Collect live telemetry for NVIDIA GPUs, degrading gracefully to an empty list."""
    try:
        return _collect_via_pynvml()
    except Exception:
        pass
    try:
        return _collect_via_nvidia_smi()
    except Exception:
        return []
