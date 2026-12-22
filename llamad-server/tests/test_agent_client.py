"""Unit tests for AgentClient (remote httpx, in-process local, and 502 errors)."""

from __future__ import annotations

import stat
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

from llamad.agent.app import create_agent_app
from llamad.config import AgentSettings
from llamad.coordinator.agent_client import AgentClient
from llamad.coordinator.db import StoredNode
from llamad.coordinator.errors import ApiError
from llamad.runtime.rpc_manager import RpcServerManager
from llamad.schemas import GpuTelemetry


def _make_dummy_rpc(tmp_path: Path) -> Path:
    script = tmp_path / "dummy_rpc.py"
    script.write_text(
        f"#!{sys.executable}\nimport time\nprint('rpc ready', flush=True)\ntime.sleep(30)\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script


async def test_agent_client_local_and_remote_and_unreachable(tmp_path: Path):
    script = _make_dummy_rpc(tmp_path)
    fake_gpu = GpuTelemetry(
        index=0,
        name="NVIDIA RTX 4090",
        vramTotalMb=24576,
        vramUsedMb=8000,
        vramFreeMb=16576,
        temperatureC=52,
        utilizationPct=20,
    )

    # Remote agent ASGI app
    agent_app = create_agent_app(
        settings=AgentSettings(_env_file=None, AGENT_TOKEN="tok", RPC_SERVER_BIN=str(script)),
        gpu_collector=lambda: [fake_gpu],
    )
    remote_http = httpx.AsyncClient(transport=httpx.ASGITransport(app=agent_app))

    local_rpc = RpcServerManager(rpc_server_bin=str(script))
    client = AgentClient(
        agent_token="tok",
        local_rpc_manager=local_rpc,
        gpu_collector=lambda: [fake_gpu],
        http_client=remote_http,
    )

    now = datetime.now(timezone.utc)
    local_node = StoredNode("node-local", "local", "127.0.0.1", 9090, 50052, True, now)
    remote_node = StoredNode("node-ameno", "ameno", "ameno.local", 9090, 50052, False, now)

    try:
        # Local in-process path
        st_local = await client.get_status(local_node)
        assert st_local.rpc.status == "stopped"
        assert len(st_local.gpus) == 1
        started_local = await client.rpc_action(local_node, "start")
        assert started_local.status == "running"
        await client.rpc_action(local_node, "stop")

        # Remote ASGI path
        st_remote = await client.get_status(remote_node)
        assert st_remote.rpc.status == "stopped"
        started_remote = await client.rpc_action(remote_node, "start")
        assert started_remote.status == "running"
        await client.rpc_action(remote_node, "stop")

        # Unreachable agent -> 502 AGENT_UNREACHABLE
        def failing_handler(_req: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("connection refused")

        bad_client = AgentClient(
            agent_token="tok",
            local_rpc_manager=local_rpc,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(failing_handler)),
        )
        with pytest.raises(ApiError) as exc_info:
            await bad_client.get_status(remote_node)
        assert exc_info.value.status_code == 502
        assert exc_info.value.code == "AGENT_UNREACHABLE"
        await bad_client.close()
    finally:
        await remote_http.aclose()
        await local_rpc.stop()
