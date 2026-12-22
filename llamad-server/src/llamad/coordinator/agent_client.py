"""Client for communicating with remote GPU agents (httpx) and local node in-process."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from typing import Literal

import httpx

from llamad.coordinator.db import StoredNode
from llamad.coordinator.errors import ApiError
from llamad.runtime.gpu_nvidia import collect_nvidia_gpus
from llamad.runtime.process import format_sse
from llamad.runtime.rpc_manager import RpcServerManager
from llamad.schemas import AgentStatusResponse, GpuTelemetry, RpcStatus


class AgentClient:
    """Routes node telemetry and rpc-server calls to in-process local manager or remote HTTP agent."""

    def __init__(
        self,
        agent_token: str,
        local_rpc_manager: RpcServerManager,
        timeout_seconds: float = 5.0,
        gpu_collector: Callable[[], list[GpuTelemetry]] | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._token = agent_token
        self._local_rpc = local_rpc_manager
        self._gpu_collector = gpu_collector or collect_nvidia_gpus
        self._owns_client = http_client is None
        self._http = http_client or httpx.AsyncClient(timeout=timeout_seconds)

    async def close(self) -> None:
        if self._owns_client:
            await self._http.aclose()

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    @staticmethod
    def _base_url(node: StoredNode) -> str:
        return f"http://{node.host}:{node.agentPort}"

    @staticmethod
    def _unreachable(node: StoredNode, reason: str) -> ApiError:
        return ApiError(
            status_code=502,
            code="AGENT_UNREACHABLE",
            message=f"Could not reach GPU node agent at {node.host}:{node.agentPort}.",
            details={
                "nodeId": node.id,
                "host": node.host,
                "agentPort": node.agentPort,
                "reason": reason,
            },
        )

    async def get_status(self, node: StoredNode) -> AgentStatusResponse:
        if node.isLocal:
            return AgentStatusResponse(
                rpc=self._local_rpc.status(),
                gpus=self._gpu_collector(),
            )
        try:
            resp = await self._http.get(
                f"{self._base_url(node)}/agent/v1/status",
                headers=self._headers(),
            )
            resp.raise_for_status()
            return AgentStatusResponse.model_validate(resp.json())
        except (httpx.HTTPError, ValueError) as exc:
            raise self._unreachable(node, str(exc)) from exc

    async def rpc_action(
        self,
        node: StoredNode,
        action: Literal["start", "stop", "restart"],
    ) -> RpcStatus:
        if node.isLocal:
            if action == "start":
                return await self._local_rpc.start()
            if action == "stop":
                return await self._local_rpc.stop()
            return await self._local_rpc.restart()

        try:
            resp = await self._http.post(
                f"{self._base_url(node)}/agent/v1/rpc/{action}",
                headers=self._headers(),
            )
            resp.raise_for_status()
            return RpcStatus.model_validate(resp.json())
        except (httpx.HTTPError, ValueError) as exc:
            raise self._unreachable(node, str(exc)) from exc

    async def stream_rpc_logs(
        self,
        node: StoredNode,
        tail: int = 100,
        once: bool = False,
    ) -> AsyncIterator[str]:
        if node.isLocal:
            if once:
                for item in self._local_rpc.tail_lines(tail):
                    yield format_sse("log", item.model_dump_json())
                return
            async for item in self._local_rpc.stream_logs(tail=tail):
                yield format_sse("log", item.model_dump_json())
            return

        url = f"{self._base_url(node)}/agent/v1/rpc/logs"
        params: dict[str, str | int] = {"tail": tail}
        if once:
            params["once"] = "true"
        try:
            async with self._http.stream(
                "GET",
                url,
                params=params,
                headers=self._headers(),
            ) as resp:
                resp.raise_for_status()
                async for chunk in resp.aiter_text():
                    if chunk:
                        yield chunk
        except httpx.HTTPError as exc:
            raise self._unreachable(node, str(exc)) from exc
