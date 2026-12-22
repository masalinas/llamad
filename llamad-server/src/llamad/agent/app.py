"""FastAPI application for the GPU Node Agent (`/agent/v1`)."""

from __future__ import annotations

import hmac
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse

from llamad.config import AgentSettings
from llamad.runtime.gpu_nvidia import collect_nvidia_gpus
from llamad.runtime.process import format_sse
from llamad.runtime.rpc_manager import RpcServerManager
from llamad.schemas import AgentStatusResponse, ErrorDetail, ErrorEnvelope, GpuTelemetry, RpcStatus


class AgentAuthError(Exception):
    pass


def create_agent_app(
    settings: AgentSettings | None = None,
    rpc_manager: RpcServerManager | None = None,
    gpu_collector: Callable[[], list[GpuTelemetry]] | None = None,
) -> FastAPI:
    cfg = settings or AgentSettings()
    manager = rpc_manager or RpcServerManager(
        rpc_server_bin=cfg.rpc_server_bin,
        host=cfg.rpc_server_host,
        port=cfg.rpc_server_port,
        log_buffer_size=cfg.log_buffer_size,
    )
    collector = gpu_collector or collect_nvidia_gpus

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            await manager.stop()

    app = FastAPI(title="Llamad GPU Node Agent", version="1.0.0", lifespan=lifespan)
    app.state.rpc_manager = manager
    app.state.settings = cfg

    @app.exception_handler(AgentAuthError)
    async def handle_auth_error(_request: Request, _exc: AgentAuthError) -> JSONResponse:
        body = ErrorEnvelope(
            error=ErrorDetail(
                code="UNAUTHORIZED",
                message="Missing or invalid Bearer token.",
                details={},
            )
        )
        return JSONResponse(status_code=401, content=body.model_dump(mode="json"))

    def verify_token(authorization: str | None = Header(default=None)) -> None:
        if not authorization or not authorization.startswith("Bearer "):
            raise AgentAuthError()
        provided = authorization[len("Bearer ") :]
        if not hmac.compare_digest(provided, cfg.agent_token):
            raise AgentAuthError()

    @app.get(
        "/agent/v1/status",
        response_model=AgentStatusResponse,
        dependencies=[Depends(verify_token)],
    )
    async def get_status() -> AgentStatusResponse:
        return AgentStatusResponse(rpc=manager.status(), gpus=collector())

    @app.post(
        "/agent/v1/rpc/start",
        response_model=RpcStatus,
        dependencies=[Depends(verify_token)],
    )
    async def start_rpc() -> RpcStatus:
        return await manager.start()

    @app.post(
        "/agent/v1/rpc/stop",
        response_model=RpcStatus,
        dependencies=[Depends(verify_token)],
    )
    async def stop_rpc() -> RpcStatus:
        return await manager.stop()

    @app.post(
        "/agent/v1/rpc/restart",
        response_model=RpcStatus,
        dependencies=[Depends(verify_token)],
    )
    async def restart_rpc() -> RpcStatus:
        return await manager.restart()

    @app.get(
        "/agent/v1/rpc/logs",
        dependencies=[Depends(verify_token)],
    )
    async def stream_rpc_logs(
        tail: int = Query(default=100, ge=0),
        once: bool = Query(default=False, include_in_schema=False),
    ) -> StreamingResponse:
        async def event_gen() -> AsyncIterator[str]:
            if once:
                for item in manager.tail_lines(tail):
                    yield format_sse("log", item.model_dump_json())
                return
            async for item in manager.stream_logs(tail=tail):
                yield format_sse("log", item.model_dump_json())

        return StreamingResponse(event_gen(), media_type="text/event-stream")

    return app
