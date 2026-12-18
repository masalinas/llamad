"""FastAPI Coordinator application exposing `/api/v1/*` and SSE streams."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from llamad.config import CoordinatorSettings
from llamad.coordinator.agent_client import AgentClient
from llamad.coordinator.db import CoordinatorDB, StoredNode
from llamad.coordinator.deployments import DeploymentManager
from llamad.coordinator.errors import ApiError
from llamad.coordinator.events import ClusterEventHub
from llamad.coordinator.models_scan import ModelCatalog
from llamad.runtime.gpu_nvidia import collect_nvidia_gpus
from llamad.runtime.rpc_manager import RpcServerManager
from llamad.schemas import (
    CreateDeploymentRequest,
    CreateNodeRequest,
    Deployment,
    ErrorDetail,
    ErrorEnvelope,
    GpuTelemetry,
    Model,
    Node,
    NodeMetricsEvent,
    NodeRpcStatusEvent,
    Preset,
    PresetInput,
    PreviewCommandResponse,
    RpcStatus,
)


def create_coordinator_app(
    settings: CoordinatorSettings | None = None,
    gpu_collector: Callable[[], list[GpuTelemetry]] | None = None,
    agent_http_client: httpx.AsyncClient | None = None,
    health_http_client: httpx.AsyncClient | None = None,
    enable_background_poller: bool = True,
) -> FastAPI:
    cfg = settings or CoordinatorSettings()
    db = CoordinatorDB(cfg.db_path)
    catalog = ModelCatalog(cfg.ollama_models_dir, cfg.parsed_gguf_dirs)
    event_hub = ClusterEventHub()
    local_rpc = RpcServerManager(
        rpc_server_bin=cfg.rpc_server_bin,
        host=cfg.rpc_server_host,
        port=cfg.rpc_server_port,
        log_buffer_size=cfg.log_buffer_size,
    )
    agent_client = AgentClient(
        agent_token=cfg.agent_token,
        local_rpc_manager=local_rpc,
        timeout_seconds=cfg.agent_timeout_seconds,
        gpu_collector=gpu_collector or collect_nvidia_gpus,
        http_client=agent_http_client,
    )
    deployments = DeploymentManager(
        llama_server_bin=cfg.llama_server_bin,
        db=db,
        catalog=catalog,
        event_hub=event_hub,
        log_buffer_size=cfg.log_buffer_size,
        health_client=health_http_client,
    )
    last_rpc_states: dict[str, tuple[str, int | None]] = {}

    async def build_node_view(stored: StoredNode, emit_events: bool = False) -> Node:
        try:
            st = await agent_client.get_status(stored)
            node = Node(
                id=stored.id,
                name=stored.name,
                host=stored.host,
                agentPort=stored.agentPort,
                rpcPort=stored.rpcPort,
                isLocal=stored.isLocal,
                status="online",
                rpc=st.rpc,
                gpus=st.gpus,
            )
        except ApiError:
            node = Node(
                id=stored.id,
                name=stored.name,
                host=stored.host,
                agentPort=stored.agentPort,
                rpcPort=stored.rpcPort,
                isLocal=stored.isLocal,
                status="offline",
                rpc=RpcStatus(status="unknown", pid=None, startedAt=None),
                gpus=[],
            )

        if emit_events:
            now = datetime.now(timezone.utc)
            event_hub.publish(
                "node.metrics",
                NodeMetricsEvent(
                    nodeId=node.id,
                    status=node.status,
                    timestamp=now,
                    gpus=node.gpus,
                ),
            )
            sig = (node.rpc.status, node.rpc.pid)
            if last_rpc_states.get(node.id) != sig:
                last_rpc_states[node.id] = sig
                event_hub.publish(
                    "node.rpc_status",
                    NodeRpcStatusEvent(nodeId=node.id, timestamp=now, rpc=node.rpc),
                )
        return node

    async def poll_cluster_once() -> None:
        for stored in await db.list_nodes():
            await build_node_view(stored, emit_events=True)
        await deployments.poll_health_once()

    async def poller_loop() -> None:
        while True:
            try:
                await poll_cluster_once()
            except asyncio.CancelledError:
                return
            except Exception:
                pass
            await asyncio.sleep(cfg.poll_interval_seconds)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        await db.connect()
        await db.reconcile_stale_deployments()
        catalog.scan()
        poller_task: asyncio.Task[None] | None = None
        if enable_background_poller:
            poller_task = asyncio.create_task(poller_loop())
        try:
            yield
        finally:
            if poller_task is not None:
                poller_task.cancel()
                await asyncio.gather(poller_task, return_exceptions=True)
            event_hub.close()
            await deployments.close()
            await local_rpc.stop()
            await agent_client.close()
            await db.close()

    app = FastAPI(title="Llamad Cluster Control Plane API", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.db = db
    app.state.catalog = catalog
    app.state.agent_client = agent_client
    app.state.deployments = deployments
    app.state.event_hub = event_hub
    app.state.poll_cluster_once = poll_cluster_once

    # ----------------------------------------------------- Exception Handlers
    @app.exception_handler(ApiError)
    async def handle_api_error(_request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_envelope().model_dump(mode="json"),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code="VALIDATION_ERROR",
                message="One or more request fields are invalid.",
                details={"errors": exc.errors()},
            )
        )
        return JSONResponse(status_code=400, content=envelope.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code="INTERNAL_ERROR",
                message=str(exc) or "An unexpected internal error occurred.",
                details={},
            )
        )
        return JSONResponse(status_code=500, content=envelope.model_dump(mode="json"))

    async def _require_node(node_id: str) -> StoredNode:
        node = await db.get_node(node_id)
        if node is None:
            raise ApiError(404, "NODE_NOT_FOUND", f"Node '{node_id}' was not found.", {"id": node_id})
        return node

    # ------------------------------------------------------------------ Nodes
    @app.get("/api/v1/nodes", response_model=list[Node])
    async def list_nodes() -> list[Node]:
        stored_nodes = await db.list_nodes()
        return [await build_node_view(n) for n in stored_nodes]

    @app.post("/api/v1/nodes", response_model=Node, status_code=201)
    async def create_node(payload: CreateNodeRequest) -> Node:
        stored = await db.create_node(payload)
        return await build_node_view(stored)

    @app.get("/api/v1/nodes/{id}", response_model=Node)
    async def get_node(id: str) -> Node:
        stored = await _require_node(id)
        return await build_node_view(stored)

    @app.delete("/api/v1/nodes/{id}", status_code=204)
    async def delete_node(id: str) -> Response:
        deleted = await db.delete_node(id)
        if not deleted:
            raise ApiError(404, "NODE_NOT_FOUND", f"Node '{id}' was not found.", {"id": id})
        last_rpc_states.pop(id, None)
        return Response(status_code=204)

    @app.post("/api/v1/nodes/{id}/rpc/start", response_model=RpcStatus)
    async def start_node_rpc(id: str) -> RpcStatus:
        stored = await _require_node(id)
        rpc = await agent_client.rpc_action(stored, "start")
        event_hub.publish(
            "node.rpc_status",
            NodeRpcStatusEvent(nodeId=stored.id, timestamp=datetime.now(timezone.utc), rpc=rpc),
        )
        return rpc

    @app.post("/api/v1/nodes/{id}/rpc/stop", response_model=RpcStatus)
    async def stop_node_rpc(id: str) -> RpcStatus:
        stored = await _require_node(id)
        rpc = await agent_client.rpc_action(stored, "stop")
        event_hub.publish(
            "node.rpc_status",
            NodeRpcStatusEvent(nodeId=stored.id, timestamp=datetime.now(timezone.utc), rpc=rpc),
        )
        return rpc

    @app.post("/api/v1/nodes/{id}/rpc/restart", response_model=RpcStatus)
    async def restart_node_rpc(id: str) -> RpcStatus:
        stored = await _require_node(id)
        rpc = await agent_client.rpc_action(stored, "restart")
        event_hub.publish(
            "node.rpc_status",
            NodeRpcStatusEvent(nodeId=stored.id, timestamp=datetime.now(timezone.utc), rpc=rpc),
        )
        return rpc

    @app.get("/api/v1/nodes/{id}/rpc/logs")
    async def stream_node_rpc_logs(
        id: str,
        tail: int = Query(default=100, ge=0),
        once: bool = Query(default=False, include_in_schema=False),
    ) -> StreamingResponse:
        stored = await _require_node(id)
        # Probe reachability before returning 200 SSE stream for remote nodes
        if not stored.isLocal:
            await agent_client.get_status(stored)
        return StreamingResponse(
            agent_client.stream_rpc_logs(stored, tail=tail, once=once),
            media_type="text/event-stream",
        )

    # ----------------------------------------------------------------- Models
    @app.get("/api/v1/models", response_model=list[Model])
    async def list_models() -> list[Model]:
        return catalog.list_models()

    @app.post("/api/v1/models/scan", response_model=list[Model])
    async def scan_models() -> list[Model]:
        return catalog.scan()

    # ------------------------------------------------------------ Deployments
    @app.get("/api/v1/deployments", response_model=list[Deployment])
    async def list_deployments() -> list[Deployment]:
        return await db.list_deployments()

    @app.post("/api/v1/deployments/preview-command", response_model=PreviewCommandResponse)
    async def preview_deployment_command(payload: CreateDeploymentRequest) -> PreviewCommandResponse:
        return await deployments.build_command(payload)

    @app.post("/api/v1/deployments", response_model=Deployment, status_code=201)
    async def create_deployment(payload: CreateDeploymentRequest) -> Deployment:
        return await deployments.create_deployment(payload)

    @app.get("/api/v1/deployments/{id}", response_model=Deployment)
    async def get_deployment(id: str) -> Deployment:
        dep = await db.get_deployment(id)
        if dep is None:
            raise ApiError(
                404,
                "DEPLOYMENT_NOT_FOUND",
                f"Deployment '{id}' was not found.",
                {"id": id},
            )
        return dep

    @app.delete("/api/v1/deployments/{id}", status_code=204)
    async def delete_deployment(id: str) -> Response:
        await deployments.delete_deployment(id)
        return Response(status_code=204)

    @app.post("/api/v1/deployments/{id}/stop", response_model=Deployment)
    async def stop_deployment(id: str) -> Deployment:
        return await deployments.stop_deployment(id)

    @app.post("/api/v1/deployments/{id}/restart", response_model=Deployment)
    async def restart_deployment(id: str) -> Deployment:
        return await deployments.restart_deployment(id)

    @app.get("/api/v1/deployments/{id}/logs")
    async def stream_deployment_logs(
        id: str,
        tail: int = Query(default=100, ge=0),
        once: bool = Query(default=False, include_in_schema=False),
    ) -> StreamingResponse:
        dep = await db.get_deployment(id)
        if dep is None:
            raise ApiError(
                404,
                "DEPLOYMENT_NOT_FOUND",
                f"Deployment '{id}' was not found.",
                {"id": id},
            )
        return StreamingResponse(
            deployments.stream_logs(id, tail=tail, once=once),
            media_type="text/event-stream",
        )

    # ---------------------------------------------------------------- Presets
    @app.get("/api/v1/presets", response_model=list[Preset])
    async def list_presets() -> list[Preset]:
        return await db.list_presets()

    @app.post("/api/v1/presets", response_model=Preset, status_code=201)
    async def create_preset(payload: PresetInput) -> Preset:
        return await db.create_preset(payload)

    @app.get("/api/v1/presets/{id}", response_model=Preset)
    async def get_preset(id: str) -> Preset:
        preset = await db.get_preset(id)
        if preset is None:
            raise ApiError(404, "PRESET_NOT_FOUND", f"Preset '{id}' was not found.", {"id": id})
        return preset

    @app.put("/api/v1/presets/{id}", response_model=Preset)
    async def update_preset(id: str, payload: PresetInput) -> Preset:
        preset = await db.update_preset(id, payload)
        if preset is None:
            raise ApiError(404, "PRESET_NOT_FOUND", f"Preset '{id}' was not found.", {"id": id})
        return preset

    @app.delete("/api/v1/presets/{id}", status_code=204)
    async def delete_preset(id: str) -> Response:
        deleted = await db.delete_preset(id)
        if not deleted:
            raise ApiError(404, "PRESET_NOT_FOUND", f"Preset '{id}' was not found.", {"id": id})
        return Response(status_code=204)

    # ---------------------------------------------------------- Global Events
    @app.get("/api/v1/events")
    async def stream_cluster_events() -> StreamingResponse:
        return StreamingResponse(event_hub.subscribe(), media_type="text/event-stream")

    return app
