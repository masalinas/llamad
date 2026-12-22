"""llama-server deployment command builder, lifecycle manager, and /health poller."""

from __future__ import annotations

import shlex
import uuid
from collections.abc import AsyncIterator, Callable
from datetime import datetime, timezone

import httpx

from llamad.coordinator.db import CoordinatorDB, StoredNode
from llamad.coordinator.errors import ApiError
from llamad.coordinator.events import ClusterEventHub
from llamad.coordinator.models_scan import ModelCatalog
from llamad.runtime.process import ManagedProcess, format_sse
from llamad.schemas import (
    CreateDeploymentRequest,
    Deployment,
    DeploymentStatusEvent,
    PreviewCommandResponse,
)

ACTIVE_DEPLOYMENT_STATUSES = {"starting", "loading_model", "running", "stopping"}


def _format_weight(value: float) -> str:
    return f"{value:g}"


class DeploymentManager:
    """Manages llama-server command validation, execution, health polling, and logs."""

    def __init__(
        self,
        llama_server_bin: str,
        db: CoordinatorDB,
        catalog: ModelCatalog,
        event_hub: ClusterEventHub,
        log_buffer_size: int = 2000,
        health_client: httpx.AsyncClient | None = None,
        health_url_builder: Callable[[Deployment], str] | None = None,
    ) -> None:
        self._bin = llama_server_bin
        self._db = db
        self._catalog = catalog
        self._hub = event_hub
        self._log_buffer_size = log_buffer_size
        self._processes: dict[str, ManagedProcess] = {}
        self._owns_health_client = health_client is None
        self._health_client = health_client or httpx.AsyncClient(timeout=2.0)
        self._health_url_builder = health_url_builder or self._default_health_url

    @staticmethod
    def _default_health_url(dep: Deployment) -> str:
        host = "127.0.0.1" if dep.config.host in {"0.0.0.0", "::"} else dep.config.host
        return f"http://{host}:{dep.config.port}/health"

    async def close(self) -> None:
        for proc in list(self._processes.values()):
            await proc.stop()
        self._processes.clear()
        if self._owns_health_client:
            await self._health_client.aclose()

    async def build_command(self, config: CreateDeploymentRequest) -> PreviewCommandResponse:
        resolved_model = self._catalog.validate_model_path(config.modelPath)

        nodes_by_id: dict[str, StoredNode] = {n.id: n for n in await self._db.list_nodes()}
        rpc_endpoints: list[str] = []
        weights: list[str] = []
        for entry in config.nodes:
            node = nodes_by_id.get(entry.nodeId)
            if node is None:
                raise ApiError(
                    400,
                    "NODE_NOT_FOUND",
                    f"Referenced node '{entry.nodeId}' is not registered.",
                    {"nodeId": entry.nodeId},
                )
            weights.append(_format_weight(entry.tensorSplit))
            if not node.isLocal:
                rpc_endpoints.append(f"{node.host}:{node.rpcPort}")

        args: list[str] = [self._bin, "-m", str(resolved_model)]
        if rpc_endpoints:
            args.extend(["--rpc", ",".join(rpc_endpoints)])
        args.extend(
            [
                "-ngl",
                str(config.gpuLayers),
                "-sm",
                config.splitMode,
                "-ts",
                ",".join(weights),
                "-c",
                str(config.contextSize),
                "-fa",
                config.flashAttention,
                "-ctk",
                config.cacheTypeK,
                "-ctv",
                config.cacheTypeV,
                "--host",
                config.host,
                "--port",
                str(config.port),
            ]
        )
        if config.extraArgs:
            args.extend(config.extraArgs)

        command = " ".join(shlex.quote(part) for part in args)
        return PreviewCommandResponse(command=command, args=args)

    async def _check_port_available(self, port: int, exclude_id: str | None = None) -> None:
        for dep in await self._db.list_deployments():
            if dep.id == exclude_id:
                continue
            if dep.status in ACTIVE_DEPLOYMENT_STATUSES and dep.config.port == port:
                raise ApiError(
                    409,
                    "PORT_IN_USE",
                    f"El puerto {port} ya esta ocupado por otro despliegue activo.",
                    {"port": port, "deploymentId": dep.id},
                )

    def _emit_status(self, dep: Deployment) -> None:
        self._hub.publish(
            "deployment.status",
            DeploymentStatusEvent(
                deploymentId=dep.id,
                status=dep.status,
                pid=dep.pid,
                timestamp=datetime.now(timezone.utc),
                errorMessage=dep.errorMessage,
            ),
        )

    async def create_deployment(self, config: CreateDeploymentRequest) -> Deployment:
        preview = await self.build_command(config)
        await self._check_port_available(config.port)

        dep_id = f"dep-{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc)
        proc = ManagedProcess(log_buffer_size=self._log_buffer_size)
        try:
            pid = await proc.start(preview.args)
        except OSError as exc:
            raise ApiError(
                500,
                "SPAWN_FAILED",
                f"Failed to start llama-server: {exc}",
                {"binary": self._bin},
            ) from exc

        self._processes[dep_id] = proc
        dep = Deployment(
            id=dep_id,
            name=config.name,
            status="starting",
            pid=pid,
            endpointUrl=f"http://{config.host}:{config.port}",
            command=preview.command,
            args=preview.args,
            config=config,
            createdAt=now,
            startedAt=now,
            stoppedAt=None,
            errorMessage=None,
        )
        await self._db.upsert_deployment(dep)
        self._emit_status(dep)
        return dep

    async def stop_deployment(self, deployment_id: str) -> Deployment:
        dep = await self._db.get_deployment(deployment_id)
        if dep is None:
            raise ApiError(
                404,
                "DEPLOYMENT_NOT_FOUND",
                f"Deployment '{deployment_id}' was not found.",
                {"id": deployment_id},
            )
        proc = self._processes.get(deployment_id)
        if proc is not None:
            await proc.stop()
            proc._last_error = None

        updated = dep.model_copy(
            update={
                "status": "stopped",
                "pid": None,
                "stoppedAt": datetime.now(timezone.utc),
                "errorMessage": None,
            }
        )
        await self._db.upsert_deployment(updated)
        self._emit_status(updated)
        return updated

    async def restart_deployment(self, deployment_id: str) -> Deployment:
        dep = await self._db.get_deployment(deployment_id)
        if dep is None:
            raise ApiError(
                404,
                "DEPLOYMENT_NOT_FOUND",
                f"Deployment '{deployment_id}' was not found.",
                {"id": deployment_id},
            )

        preview = await self.build_command(dep.config)
        await self._check_port_available(dep.config.port, exclude_id=deployment_id)

        old_proc = self._processes.get(deployment_id)
        if old_proc is not None:
            await old_proc.stop()

        proc = ManagedProcess(log_buffer_size=self._log_buffer_size)
        try:
            pid = await proc.start(preview.args)
        except OSError as exc:
            raise ApiError(
                500,
                "SPAWN_FAILED",
                f"Failed to restart llama-server: {exc}",
                {"binary": self._bin},
            ) from exc

        self._processes[deployment_id] = proc
        now = datetime.now(timezone.utc)
        updated = dep.model_copy(
            update={
                "status": "starting",
                "pid": pid,
                "command": preview.command,
                "args": preview.args,
                "startedAt": now,
                "stoppedAt": None,
                "errorMessage": None,
            }
        )
        await self._db.upsert_deployment(updated)
        self._emit_status(updated)
        return updated

    async def delete_deployment(self, deployment_id: str) -> None:
        dep = await self._db.get_deployment(deployment_id)
        if dep is None:
            raise ApiError(
                404,
                "DEPLOYMENT_NOT_FOUND",
                f"Deployment '{deployment_id}' was not found.",
                {"id": deployment_id},
            )
        if dep.status in ACTIVE_DEPLOYMENT_STATUSES:
            raise ApiError(
                409,
                "DEPLOYMENT_ACTIVE",
                f"Cannot delete active deployment '{deployment_id}'. Stop it first.",
                {"id": deployment_id, "status": dep.status},
            )
        self._processes.pop(deployment_id, None)
        await self._db.delete_deployment(deployment_id)

    async def stream_logs(
        self,
        deployment_id: str,
        tail: int = 100,
        once: bool = False,
    ) -> AsyncIterator[str]:
        dep = await self._db.get_deployment(deployment_id)
        if dep is None:
            raise ApiError(
                404,
                "DEPLOYMENT_NOT_FOUND",
                f"Deployment '{deployment_id}' was not found.",
                {"id": deployment_id},
            )
        proc = self._processes.get(deployment_id)
        if proc is None:
            return
        if once:
            for item in proc.tail_lines(tail):
                yield format_sse("log", item.model_dump_json())
            return
        async for item in proc.stream_logs(tail=tail):
            yield format_sse("log", item.model_dump_json())

    async def poll_health_once(self) -> None:
        """Inspect active deployments' process liveness and `/health` endpoint."""
        deps = await self._db.list_deployments()
        for dep in deps:
            if dep.status not in ACTIVE_DEPLOYMENT_STATUSES:
                continue
            proc = self._processes.get(dep.id)
            if proc is not None and not proc.is_running:
                new_status = "error" if (proc.returncode not in (0, None)) else "stopped"
                updated = dep.model_copy(
                    update={
                        "status": new_status,
                        "pid": None,
                        "stoppedAt": datetime.now(timezone.utc),
                        "errorMessage": proc.last_error,
                    }
                )
                await self._db.upsert_deployment(updated)
                self._emit_status(updated)
                continue

            url = self._health_url_builder(dep)
            new_state = dep.status
            try:
                resp = await self._health_client.get(url)
                if resp.status_code == 200:
                    new_state = "running"
                elif resp.status_code == 503:
                    new_state = "loading_model"
            except httpx.HTTPError:
                # Server not listening yet while starting
                pass

            if new_state != dep.status:
                updated = dep.model_copy(update={"status": new_state})
                await self._db.upsert_deployment(updated)
                self._emit_status(updated)
