"""Unit tests for DeploymentManager (command builder, port conflict, /health polling)."""

from __future__ import annotations

import stat
import sys
from pathlib import Path

import httpx
import pytest

from llamad.coordinator.db import CoordinatorDB
from llamad.coordinator.deployments import DeploymentManager
from llamad.coordinator.errors import ApiError
from llamad.coordinator.events import ClusterEventHub
from llamad.coordinator.models_scan import ModelCatalog
from llamad.schemas import CreateDeploymentRequest, CreateNodeRequest, DeploymentNodeSplit


def _make_dummy_llama(tmp_path: Path) -> Path:
    script = tmp_path / "fake_llama_server.py"
    script.write_text(
        f"#!{sys.executable}\n"
        "import sys, time\n"
        "print('llama-server launched ' + ' '.join(sys.argv[1:]), flush=True)\n"
        "time.sleep(30)\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script


async def test_deployment_command_port_conflict_and_health_transitions(tmp_path: Path):
    llama_bin = _make_dummy_llama(tmp_path)
    gguf_dir = tmp_path / "models"
    gguf_dir.mkdir()
    model_file = gguf_dir / "llama3.3-70b-Q4_K_M.gguf"
    model_file.write_bytes(b"gguf-bytes")

    db = CoordinatorDB(tmp_path / "dep.db")
    await db.connect()
    local_node = await db.create_node(
        CreateNodeRequest(name="local", host="127.0.0.1", agentPort=9090, rpcPort=50052, isLocal=True)
    )
    remote_node = await db.create_node(
        CreateNodeRequest(
            name="ameno", host="ameno.edv.uniovi.es", agentPort=9090, rpcPort=50052, isLocal=False
        )
    )

    health_codes = [503, 200]

    def mock_health(_req: httpx.Request) -> httpx.Response:
        code = health_codes.pop(0) if health_codes else 200
        return httpx.Response(code, json={"status": "loading model" if code == 503 else "ok"})

    health_client = httpx.AsyncClient(transport=httpx.MockTransport(mock_health))
    catalog = ModelCatalog(tmp_path / "ollama", [gguf_dir])
    hub = ClusterEventHub()
    mgr = DeploymentManager(
        llama_server_bin=str(llama_bin),
        db=db,
        catalog=catalog,
        event_hub=hub,
        health_client=health_client,
    )

    cfg = CreateDeploymentRequest(
        name="llm-cluster-8081",
        modelPath=str(model_file),
        host="0.0.0.0",
        port=8081,
        splitMode="layer",
        gpuLayers=99,
        contextSize=8192,
        flashAttention="on",
        cacheTypeK="q8_0",
        cacheTypeV="q8_0",
        nodes=[
            DeploymentNodeSplit(nodeId=local_node.id, tensorSplit=0.33),
            DeploymentNodeSplit(nodeId=remote_node.id, tensorSplit=0.67),
        ],
        extraArgs=["--metrics"],
    )

    try:
        # 1. Preview command
        preview = await mgr.build_command(cfg)
        assert "--rpc" in preview.args
        assert "ameno.edv.uniovi.es:50052" in preview.args
        assert "-ts" in preview.args and "0.33,0.67" in preview.args
        assert "-ctk" in preview.args and "q8_0" in preview.args
        assert "--metrics" in preview.args

        # 2. Create deployment
        dep = await mgr.create_deployment(cfg)
        assert dep.status == "starting"
        assert dep.pid is not None

        # 3. Port conflict -> 409 PORT_IN_USE
        with pytest.raises(ApiError) as exc_info:
            await mgr.create_deployment(cfg)
        assert exc_info.value.status_code == 409
        assert exc_info.value.code == "PORT_IN_USE"

        # 4. Health transitions: 503 -> loading_model, 200 -> running
        await mgr.poll_health_once()
        dep_loading = await db.get_deployment(dep.id)
        assert dep_loading is not None and dep_loading.status == "loading_model"

        await mgr.poll_health_once()
        dep_running = await db.get_deployment(dep.id)
        assert dep_running is not None and dep_running.status == "running"

        # 5. Stop and delete
        stopped = await mgr.stop_deployment(dep.id)
        assert stopped.status == "stopped"
        await mgr.delete_deployment(dep.id)
        assert await db.get_deployment(dep.id) is None
    finally:
        await mgr.close()
        await health_client.aclose()
        await db.close()
