"""Lifecycle manager for the local rpc-server process."""

from __future__ import annotations

from collections.abc import AsyncIterator

from llamad.runtime.process import ManagedProcess
from llamad.schemas import LogLineEvent, RpcStatus


class RpcServerManager:
    """Controls `rpc-server` using only locally configured binary and bind settings."""

    def __init__(
        self,
        rpc_server_bin: str,
        host: str = "0.0.0.0",
        port: int = 50052,
        log_buffer_size: int = 2000,
    ) -> None:
        self._bin = rpc_server_bin
        self._host = host
        self._port = port
        self._process = ManagedProcess(log_buffer_size=log_buffer_size)

    def build_argv(self) -> list[str]:
        return [self._bin, "-H", self._host, "-p", str(self._port)]

    def status(self) -> RpcStatus:
        if self._process.is_running:
            return RpcStatus(
                status="running",
                pid=self._process.pid,
                startedAt=self._process.started_at,
                errorMessage=None,
            )
        if self._process.last_error:
            return RpcStatus(
                status="error",
                pid=None,
                startedAt=None,
                errorMessage=self._process.last_error,
            )
        return RpcStatus(status="stopped", pid=None, startedAt=None, errorMessage=None)

    async def start(self) -> RpcStatus:
        if not self._process.is_running:
            await self._process.start(self.build_argv())
        return self.status()

    async def stop(self) -> RpcStatus:
        await self._process.stop()
        # Intentional stop clears previous exit error
        self._process._last_error = None
        return self.status()

    async def restart(self) -> RpcStatus:
        await self.stop()
        return await self.start()

    def tail_lines(self, tail: int = 100) -> list[LogLineEvent]:
        return self._process.tail_lines(tail)

    async def stream_logs(self, tail: int = 100) -> AsyncIterator[LogLineEvent]:
        async for line in self._process.stream_logs(tail=tail):
            yield line
