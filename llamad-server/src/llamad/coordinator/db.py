"""Async SQLite persistence for nodes, presets, and deployments."""

from __future__ import annotations

import json
import os
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import aiosqlite

from llamad.coordinator.errors import ApiError
from llamad.schemas import (
    CreateDeploymentRequest,
    CreateNodeRequest,
    Deployment,
    DeploymentStatus,
    Preset,
    PresetInput,
)


@dataclass(slots=True)
class StoredNode:
    id: str
    name: str
    host: str
    agentPort: int
    rpcPort: int
    isLocal: bool
    createdAt: datetime


def _pid_is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


class CoordinatorDB:
    """SQLite persistence layer with startup PID reconciliation."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        if str(self._db_path) != ":memory:":
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(str(self._db_path))
        self._conn.row_factory = aiosqlite.Row
        await self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS nodes (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                host TEXT NOT NULL,
                agent_port INTEGER NOT NULL,
                rpc_port INTEGER NOT NULL,
                is_local INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS presets (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                config_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS deployments (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                status TEXT NOT NULL,
                pid INTEGER,
                endpoint_url TEXT,
                command TEXT NOT NULL,
                args_json TEXT NOT NULL,
                config_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                started_at TEXT,
                stopped_at TEXT,
                error_message TEXT
            );
            """
        )
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("Database is not connected")
        return self._conn

    # ------------------------------------------------------------------ Nodes
    async def list_nodes(self) -> list[StoredNode]:
        async with self.conn.execute("SELECT * FROM nodes ORDER BY created_at ASC") as cur:
            rows = await cur.fetchall()
        return [self._row_to_node(r) for r in rows]

    async def get_node(self, node_id: str) -> StoredNode | None:
        async with self.conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)) as cur:
            row = await cur.fetchone()
        return self._row_to_node(row) if row else None

    async def create_node(self, payload: CreateNodeRequest, node_id: str | None = None) -> StoredNode:
        nid = node_id or f"node-{uuid.uuid4().hex[:8]}"
        now = _utc_now()
        try:
            await self.conn.execute(
                """
                INSERT INTO nodes (id, name, host, agent_port, rpc_port, is_local, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    nid,
                    payload.name,
                    payload.host,
                    payload.agentPort,
                    payload.rpcPort,
                    1 if payload.isLocal else 0,
                    now.isoformat(),
                ),
            )
            await self.conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ApiError(
                409,
                "NODE_ALREADY_EXISTS",
                f"A node named '{payload.name}' already exists.",
                {"name": payload.name},
            ) from exc
        return StoredNode(
            id=nid,
            name=payload.name,
            host=payload.host,
            agentPort=payload.agentPort,
            rpcPort=payload.rpcPort,
            isLocal=payload.isLocal,
            createdAt=now,
        )

    async def delete_node(self, node_id: str) -> bool:
        cur = await self.conn.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
        await self.conn.commit()
        return cur.rowcount > 0

    @staticmethod
    def _row_to_node(row: aiosqlite.Row) -> StoredNode:
        return StoredNode(
            id=row["id"],
            name=row["name"],
            host=row["host"],
            agentPort=int(row["agent_port"]),
            rpcPort=int(row["rpc_port"]),
            isLocal=bool(row["is_local"]),
            createdAt=datetime.fromisoformat(row["created_at"]),
        )

    # ---------------------------------------------------------------- Presets
    async def list_presets(self) -> list[Preset]:
        async with self.conn.execute("SELECT * FROM presets ORDER BY created_at ASC") as cur:
            rows = await cur.fetchall()
        return [self._row_to_preset(r) for r in rows]

    async def get_preset(self, preset_id: str) -> Preset | None:
        async with self.conn.execute("SELECT * FROM presets WHERE id = ?", (preset_id,)) as cur:
            row = await cur.fetchone()
        return self._row_to_preset(row) if row else None

    async def create_preset(self, payload: PresetInput, preset_id: str | None = None) -> Preset:
        pid = preset_id or f"preset-{uuid.uuid4().hex[:8]}"
        now = _utc_now()
        try:
            await self.conn.execute(
                """
                INSERT INTO presets (id, name, description, config_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    pid,
                    payload.name,
                    payload.description,
                    payload.config.model_dump_json(),
                    now.isoformat(),
                    now.isoformat(),
                ),
            )
            await self.conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ApiError(
                409,
                "PRESET_ALREADY_EXISTS",
                f"A preset named '{payload.name}' already exists.",
                {"name": payload.name},
            ) from exc
        return Preset(
            id=pid,
            name=payload.name,
            description=payload.description,
            config=payload.config,
            createdAt=now,
            updatedAt=now,
        )

    async def update_preset(self, preset_id: str, payload: PresetInput) -> Preset | None:
        existing = await self.get_preset(preset_id)
        if existing is None:
            return None
        now = _utc_now()
        try:
            await self.conn.execute(
                """
                UPDATE presets
                SET name = ?, description = ?, config_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    payload.name,
                    payload.description,
                    payload.config.model_dump_json(),
                    now.isoformat(),
                    preset_id,
                ),
            )
            await self.conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ApiError(
                409,
                "PRESET_ALREADY_EXISTS",
                f"A preset named '{payload.name}' already exists.",
                {"name": payload.name},
            ) from exc
        return Preset(
            id=preset_id,
            name=payload.name,
            description=payload.description,
            config=payload.config,
            createdAt=existing.createdAt,
            updatedAt=now,
        )

    async def delete_preset(self, preset_id: str) -> bool:
        cur = await self.conn.execute("DELETE FROM presets WHERE id = ?", (preset_id,))
        await self.conn.commit()
        return cur.rowcount > 0

    @staticmethod
    def _row_to_preset(row: aiosqlite.Row) -> Preset:
        return Preset(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            config=CreateDeploymentRequest.model_validate_json(row["config_json"]),
            createdAt=datetime.fromisoformat(row["created_at"]),
            updatedAt=datetime.fromisoformat(row["updated_at"]),
        )

    # ------------------------------------------------------------ Deployments
    async def list_deployments(self) -> list[Deployment]:
        async with self.conn.execute("SELECT * FROM deployments ORDER BY created_at ASC") as cur:
            rows = await cur.fetchall()
        return [self._row_to_deployment(r) for r in rows]

    async def get_deployment(self, deployment_id: str) -> Deployment | None:
        async with self.conn.execute(
            "SELECT * FROM deployments WHERE id = ?", (deployment_id,)
        ) as cur:
            row = await cur.fetchone()
        return self._row_to_deployment(row) if row else None

    async def upsert_deployment(self, dep: Deployment) -> None:
        await self.conn.execute(
            """
            INSERT INTO deployments (
                id, name, status, pid, endpoint_url, command, args_json, config_json,
                created_at, started_at, stopped_at, error_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                status = excluded.status,
                pid = excluded.pid,
                endpoint_url = excluded.endpoint_url,
                command = excluded.command,
                args_json = excluded.args_json,
                config_json = excluded.config_json,
                started_at = excluded.started_at,
                stopped_at = excluded.stopped_at,
                error_message = excluded.error_message
            """,
            (
                dep.id,
                dep.name,
                dep.status,
                dep.pid,
                dep.endpointUrl,
                dep.command,
                json.dumps(dep.args),
                dep.config.model_dump_json(),
                dep.createdAt.isoformat(),
                dep.startedAt.isoformat() if dep.startedAt else None,
                dep.stoppedAt.isoformat() if dep.stoppedAt else None,
                dep.errorMessage,
            ),
        )
        await self.conn.commit()

    async def delete_deployment(self, deployment_id: str) -> bool:
        cur = await self.conn.execute("DELETE FROM deployments WHERE id = ?", (deployment_id,))
        await self.conn.commit()
        return cur.rowcount > 0

    async def reconcile_stale_deployments(self) -> int:
        """Mark persisted active deployments whose PID is no longer alive as stopped."""
        active_states: tuple[DeploymentStatus, ...] = ("starting", "loading_model", "running", "stopping")
        deps = await self.list_deployments()
        reconciled = 0
        now = _utc_now()
        for dep in deps:
            if dep.status in active_states:
                alive = dep.pid is not None and _pid_is_alive(dep.pid)
                if not alive:
                    updated = dep.model_copy(
                        update={
                            "status": "stopped",
                            "pid": None,
                            "stoppedAt": now,
                            "errorMessage": "Process no longer running after coordinator restart.",
                        }
                    )
                    await self.upsert_deployment(updated)
                    reconciled += 1
        return reconciled

    @staticmethod
    def _row_to_deployment(row: aiosqlite.Row) -> Deployment:
        return Deployment(
            id=row["id"],
            name=row["name"],
            status=row["status"],
            pid=row["pid"],
            endpointUrl=row["endpoint_url"],
            command=row["command"],
            args=json.loads(row["args_json"]),
            config=CreateDeploymentRequest.model_validate_json(row["config_json"]),
            createdAt=datetime.fromisoformat(row["created_at"]),
            startedAt=_parse_dt(row["started_at"]),
            stoppedAt=_parse_dt(row["stopped_at"]),
            errorMessage=row["error_message"],
        )
