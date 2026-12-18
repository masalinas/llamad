"""End-to-end integration tests across Coordinator (`/api/v1`) and Agent (`/agent/v1`)."""

from __future__ import annotations

import asyncio
import json
import stat
import sys
from pathlib import Path

import httpx

from llamad.agent.app import create_agent_app
from llamad.config import AgentSettings, CoordinatorSettings
from llamad.coordinator.app import create_coordinator_app
from llamad.schemas import GpuTelemetry


def _make_dummy_bin(tmp_path: Path, filename: str, message: str) -> Path:
    script = tmp_path / filename
    script.write_text(
        f"#!{sys.executable}\n"
        "import sys, time\n"
        f"print({message!r} + ' ' + ' '.join(sys.argv[1:]), flush=True)\n"
        "time.sleep(30)\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script


async def test_full_coordinator_and_agent_e2e(tmp_path: Path):
    rpc_bin = _make_dummy_bin(tmp_path, "fake_rpc.py", "RPC_STARTED")
    llama_bin = _make_dummy_bin(tmp_path, "fake_llama.py", "LLAMA_STARTED")

    # Prepare fake Ollama manifest + blob and standalone GGUF
    ollama_dir = tmp_path / "ollama"
    blobs_dir = ollama_dir / "blobs"
    manifest_dir = ollama_dir / "manifests" / "registry.ollama.ai" / "library" / "llama3.3"
    blobs_dir.mkdir(parents=True)
    manifest_dir.mkdir(parents=True)
    digest = "sha256:4824460d29f2058aaf6e1118a63a7a197a09bed509f0e7d4e2efb1ee273b447d"
    blob_file = blobs_dir / digest.replace(":", "-")
    blob_file.write_bytes(b"fake-blob-data")
    (manifest_dir / "70b-q4_K_M").write_text(
        json.dumps(
            {
                "layers": [
                    {
                        "mediaType": "application/vnd.ollama.image.model",
                        "digest": digest,
                        "size": 42518020096,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    fake_gpu = GpuTelemetry(
        index=0,
        name="NVIDIA RTX 4090",
        vramTotalMb=24576,
        vramUsedMb=12400,
        vramFreeMb=12176,
        temperatureC=58,
        utilizationPct=42,
    )

    # 1. Spin up remote Agent ASGI app
    agent_app = create_agent_app(
        settings=AgentSettings(_env_file=None, AGENT_TOKEN="cluster-secret", RPC_SERVER_BIN=str(rpc_bin)),
        gpu_collector=lambda: [fake_gpu],
    )
    agent_http = httpx.AsyncClient(transport=httpx.ASGITransport(app=agent_app))

    # Mock llama-server /health -> 200 ok
    health_http = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _req: httpx.Response(200, json={"status": "ok"}))
    )

    # 2. Spin up Coordinator ASGI app wired to the Agent ASGI app
    coord_settings = CoordinatorSettings(
        _env_file=None,
        LLAMA_SERVER_BIN=str(llama_bin),
        RPC_SERVER_BIN=str(rpc_bin),
        OLLAMA_MODELS_DIR=ollama_dir,
        GGUF_MODELS_DIRS="",
        AGENT_TOKEN="cluster-secret",
        DB_PATH=tmp_path / "e2e.db",
    )
    coord_app = create_coordinator_app(
        settings=coord_settings,
        gpu_collector=lambda: [fake_gpu],
        agent_http_client=agent_http,
        health_http_client=health_http,
        enable_background_poller=False,
    )

    async with coord_app.router.lifespan_context(coord_app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=coord_app),
            base_url="http://coordinator",
        ) as api:
            # --- Register local and remote nodes ---
            r_local = await api.post(
                "/api/v1/nodes",
                json={
                    "name": "local",
                    "host": "127.0.0.1",
                    "agentPort": 9090,
                    "rpcPort": 50052,
                    "isLocal": True,
                },
            )
            assert r_local.status_code == 201
            local_id = r_local.json()["id"]

            r_remote = await api.post(
                "/api/v1/nodes",
                json={
                    "name": "ameno.edv.uniovi.es",
                    "host": "ameno.edv.uniovi.es",
                    "agentPort": 9090,
                    "rpcPort": 50052,
                    "isLocal": False,
                },
            )
            assert r_remote.status_code == 201
            remote_id = r_remote.json()["id"]
            assert r_remote.json()["status"] == "online"
            assert r_remote.json()["gpus"][0]["name"] == "NVIDIA RTX 4090"

            r_nodes = await api.get("/api/v1/nodes")
            assert r_nodes.status_code == 200
            assert len(r_nodes.json()) == 2

            # --- Remote rpc-server start, logs, restart, stop ---
            r_rpc_start = await api.post(f"/api/v1/nodes/{remote_id}/rpc/start")
            assert r_rpc_start.status_code == 200
            assert r_rpc_start.json()["status"] == "running"

            for _ in range(40):
                if agent_app.state.rpc_manager.tail_lines(10):
                    break
                await asyncio.sleep(0.05)

            r_rpc_logs = await api.get(f"/api/v1/nodes/{remote_id}/rpc/logs?tail=10&once=true")
            assert r_rpc_logs.status_code == 200
            assert r_rpc_logs.headers["content-type"].startswith("text/event-stream")
            assert "RPC_STARTED" in r_rpc_logs.text

            r_rpc_restart = await api.post(f"/api/v1/nodes/{remote_id}/rpc/restart")
            assert r_rpc_restart.status_code == 200

            # --- Models list & scan ---
            r_models = await api.get("/api/v1/models")
            assert r_models.status_code == 200
            assert len(r_models.json()) == 1
            model_path = r_models.json()[0]["path"]

            r_scan = await api.post("/api/v1/models/scan")
            assert r_scan.status_code == 200
            assert r_scan.json()[0]["name"] == "llama3.3:70b-q4_K_M"

            # --- Deployment preview, create, conflict, logs, stop, restart, delete ---
            dep_payload = {
                "name": "llm-cluster-8081",
                "modelPath": model_path,
                "host": "0.0.0.0",
                "port": 8081,
                "splitMode": "layer",
                "gpuLayers": 99,
                "contextSize": 8192,
                "flashAttention": "on",
                "cacheTypeK": "q8_0",
                "cacheTypeV": "q8_0",
                "nodes": [
                    {"nodeId": local_id, "tensorSplit": 0.33},
                    {"nodeId": remote_id, "tensorSplit": 0.67},
                ],
                "extraArgs": [],
            }

            r_prev = await api.post("/api/v1/deployments/preview-command", json=dep_payload)
            assert r_prev.status_code == 200
            assert "--rpc" in r_prev.json()["args"]

            # Subscribe to global SSE event hub to verify event delivery
            received_frames: list[str] = []

            async def collect_events():
                async for frame in coord_app.state.event_hub.subscribe():
                    received_frames.append(frame)
                    if len(received_frames) >= 3:
                        break

            event_task = asyncio.create_task(collect_events())
            await asyncio.sleep(0.02)

            r_dep = await api.post("/api/v1/deployments", json=dep_payload)
            assert r_dep.status_code == 201
            dep_id = r_dep.json()["id"]

            # Duplicate port -> 409 PORT_IN_USE
            r_conflict = await api.post("/api/v1/deployments", json=dep_payload)
            assert r_conflict.status_code == 409
            assert r_conflict.json()["error"]["code"] == "PORT_IN_USE"

            # Trigger one poll cycle -> emits node.metrics, node.rpc_status, deployment.status
            await coord_app.state.poll_cluster_once()
            await asyncio.wait_for(event_task, timeout=2.0)
            joined_events = "".join(received_frames)
            assert "event: deployment.status" in joined_events
            assert "event: node.metrics" in joined_events

            r_dep_get = await api.get(f"/api/v1/deployments/{dep_id}")
            assert r_dep_get.status_code == 200
            assert r_dep_get.json()["status"] == "running"

            for _ in range(40):
                proc = coord_app.state.deployments._processes.get(dep_id)
                if proc and proc.tail_lines(10):
                    break
                await asyncio.sleep(0.05)

            r_dep_logs = await api.get(f"/api/v1/deployments/{dep_id}/logs?tail=10&once=true")
            assert r_dep_logs.status_code == 200
            assert "LLAMA_STARTED" in r_dep_logs.text

            r_dep_stop = await api.post(f"/api/v1/deployments/{dep_id}/stop")
            assert r_dep_stop.status_code == 200
            assert r_dep_stop.json()["status"] == "stopped"

            r_dep_del = await api.delete(f"/api/v1/deployments/{dep_id}")
            assert r_dep_del.status_code == 204

            # --- Presets CRUD ---
            r_pre = await api.post(
                "/api/v1/presets",
                json={"name": "Llama 70B", "description": "Default", "config": dep_payload},
            )
            assert r_pre.status_code == 201
            preset_id = r_pre.json()["id"]

            r_pre_upd = await api.put(
                f"/api/v1/presets/{preset_id}",
                json={"name": "Llama 70B v2", "description": "Updated", "config": dep_payload},
            )
            assert r_pre_upd.status_code == 200
            assert r_pre_upd.json()["name"] == "Llama 70B v2"

            assert (await api.get("/api/v1/presets")).status_code == 200
            assert (await api.delete(f"/api/v1/presets/{preset_id}")).status_code == 204

            # --- Uniform ErrorEnvelope on 404 & 400 ---
            r_404 = await api.get("/api/v1/nodes/does-not-exist")
            assert r_404.status_code == 404
            assert "error" in r_404.json() and r_404.json()["error"]["code"] == "NODE_NOT_FOUND"

            r_400 = await api.post("/api/v1/nodes", json={"name": ""})
            assert r_400.status_code == 400
            assert r_400.json()["error"]["code"] == "VALIDATION_ERROR"

            # Stop remote rpc and delete nodes
            assert (await api.post(f"/api/v1/nodes/{remote_id}/rpc/stop")).status_code == 200
            assert (await api.delete(f"/api/v1/nodes/{remote_id}")).status_code == 204
            assert (await api.delete(f"/api/v1/nodes/{local_id}")).status_code == 204

    await agent_app.state.rpc_manager.stop()
    await agent_http.aclose()
    await health_http.aclose()
