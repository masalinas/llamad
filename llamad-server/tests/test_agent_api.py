"""API tests for the GPU Node Agent (`/agent/v1`)."""

from __future__ import annotations

import asyncio
import json
import stat
import sys
from pathlib import Path

import httpx

from llamad.agent.app import create_agent_app
from llamad.config import AgentSettings
from llamad.schemas import GpuTelemetry


def _make_dummy_rpc(tmp_path: Path) -> Path:
    script = tmp_path / "fake_rpc.py"
    script.write_text(
        f"#!{sys.executable}\n"
        "import time\n"
        "print('Starting RPC server on 0.0.0.0:50052', flush=True)\n"
        "time.sleep(30)\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script


async def test_agent_auth_status_lifecycle_and_sse_logs(tmp_path: Path):
    script = _make_dummy_rpc(tmp_path)
    settings = AgentSettings(
        _env_file=None,
        AGENT_TOKEN="secret-token-123",
        RPC_SERVER_BIN=str(script),
    )
    fake_gpus = [
        GpuTelemetry(
            index=0,
            name="NVIDIA RTX 4090",
            vramTotalMb=24576,
            vramUsedMb=12400,
            vramFreeMb=12176,
            temperatureC=58,
            utilizationPct=42,
        )
    ]
    app = create_agent_app(settings=settings, gpu_collector=lambda: fake_gpus)
    transport = httpx.ASGITransport(app=app)
    headers = {"Authorization": "Bearer secret-token-123"}

    async with httpx.AsyncClient(transport=transport, base_url="http://agent") as client:
        # Missing & wrong token -> 401
        r_no_auth = await client.get("/agent/v1/status")
        assert r_no_auth.status_code == 401
        assert r_no_auth.json()["error"]["code"] == "UNAUTHORIZED"

        r_bad = await client.get("/agent/v1/status", headers={"Authorization": "Bearer wrong"})
        assert r_bad.status_code == 401

        # Valid status
        r_status = await client.get("/agent/v1/status", headers=headers)
        assert r_status.status_code == 200
        body = r_status.json()
        assert body["rpc"]["status"] == "stopped"
        assert len(body["gpus"]) == 1
        assert body["gpus"][0]["name"] == "NVIDIA RTX 4090"

        # Start RPC (idempotent)
        r_start1 = await client.post("/agent/v1/rpc/start", headers=headers)
        assert r_start1.status_code == 200
        pid1 = r_start1.json()["pid"]
        assert r_start1.json()["status"] == "running"

        r_start2 = await client.post("/agent/v1/rpc/start", headers=headers)
        assert r_start2.status_code == 200
        assert r_start2.json()["pid"] == pid1

        # Wait for log line
        for _ in range(40):
            if app.state.rpc_manager.tail_lines(10):
                break
            await asyncio.sleep(0.05)

        # SSE log replay
        r_logs = await client.get("/agent/v1/rpc/logs?tail=10&once=true", headers=headers)
        assert r_logs.status_code == 200
        assert r_logs.headers["content-type"].startswith("text/event-stream")
        assert "event: log" in r_logs.text
        data_line = [ln for ln in r_logs.text.splitlines() if ln.startswith("data: ")][0]
        payload = json.loads(data_line[len("data: ") :])
        assert "Starting RPC server" in payload["line"]

        # Restart & Stop
        r_restart = await client.post("/agent/v1/rpc/restart", headers=headers)
        assert r_restart.status_code == 200
        assert r_restart.json()["pid"] != pid1

        r_stop = await client.post("/agent/v1/rpc/stop", headers=headers)
        assert r_stop.status_code == 200
        assert r_stop.json()["status"] == "stopped"
