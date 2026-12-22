"""Unit tests for CoordinatorDB SQLite persistence and PID reconciliation."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from llamad.coordinator.db import CoordinatorDB
from llamad.schemas import (
    CreateDeploymentRequest,
    CreateNodeRequest,
    Deployment,
    DeploymentNodeSplit,
    PresetInput,
)


def _sample_config() -> CreateDeploymentRequest:
    return CreateDeploymentRequest(
        name="dep-8081",
        modelPath="/models/llama.gguf",
        host="0.0.0.0",
        port=8081,
        splitMode="layer",
        gpuLayers=99,
        contextSize=8192,
        flashAttention="on",
        cacheTypeK="q8_0",
        cacheTypeV="q8_0",
        nodes=[DeploymentNodeSplit(nodeId="node-local", tensorSplit=1.0)],
        extraArgs=[],
    )


async def test_db_crud_and_reconciliation(tmp_path: Path):
    db_file = tmp_path / "llamad.db"
    db = CoordinatorDB(db_file)
    await db.connect()

    # Nodes CRUD
    node = await db.create_node(
        CreateNodeRequest(
            name="ameno",
            host="ameno.edv.uniovi.es",
            agentPort=9090,
            rpcPort=50052,
            isLocal=False,
        )
    )
    assert (await db.get_node(node.id)) is not None
    assert len(await db.list_nodes()) == 1

    # Presets CRUD
    preset = await db.create_preset(
        PresetInput(name="70B Preset", description="Dual GPU", config=_sample_config())
    )
    updated = await db.update_preset(
        preset.id,
        PresetInput(name="70B Preset v2", description="Updated", config=_sample_config()),
    )
    assert updated is not None and updated.name == "70B Preset v2"
    assert await db.delete_preset(preset.id) is True

    # Deployment with a dead PID persisted before restart
    now = datetime.now(timezone.utc)
    dep = Deployment(
        id="dep-stale",
        name="stale",
        status="running",
        pid=99999999,
        endpointUrl="http://0.0.0.0:8081",
        command="llama-server",
        args=["llama-server"],
        config=_sample_config(),
        createdAt=now,
        startedAt=now,
    )
    await db.upsert_deployment(dep)
    await db.close()

    # Reopen and reconcile
    db2 = CoordinatorDB(db_file)
    await db2.connect()
    reconciled = await db2.reconcile_stale_deployments()
    assert reconciled == 1
    refreshed = await db2.get_deployment("dep-stale")
    assert refreshed is not None
    assert refreshed.status == "stopped"
    assert refreshed.pid is None
    await db2.close()
