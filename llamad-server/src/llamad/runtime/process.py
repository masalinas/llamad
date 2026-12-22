"""Async subprocess manager with bounded log ring buffer and SSE fan-out."""

from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import AsyncIterator, Callable
from datetime import datetime, timezone
from typing import Literal

from llamad.schemas import LogLineEvent


class ManagedProcess:
    """Manages a single OS subprocess launched via exec (never shell)."""

    def __init__(
        self,
        log_buffer_size: int = 2000,
        on_exit: Callable[[int | None], None] | None = None,
    ) -> None:
        self._buffer: deque[LogLineEvent] = deque(maxlen=log_buffer_size)
        self._subscribers: set[asyncio.Queue[LogLineEvent | None]] = set()
        self._proc: asyncio.subprocess.Process | None = None
        self._reader_tasks: list[asyncio.Task[None]] = []
        self._wait_task: asyncio.Task[None] | None = None
        self._started_at: datetime | None = None
        self._last_error: str | None = None
        self._on_exit = on_exit
        self._lock = asyncio.Lock()

    @property
    def pid(self) -> int | None:
        if self._proc is not None and self._proc.returncode is None:
            return self._proc.pid
        return None

    @property
    def is_running(self) -> bool:
        return self._proc is not None and self._proc.returncode is None

    @property
    def started_at(self) -> datetime | None:
        return self._started_at if self.is_running else None

    @property
    def last_error(self) -> str | None:
        return self._last_error

    @property
    def returncode(self) -> int | None:
        return self._proc.returncode if self._proc is not None else None

    async def start(self, argv: list[str], cwd: str | None = None) -> int:
        if not argv:
            raise ValueError("argv must not be empty")
        async with self._lock:
            if self.is_running:
                assert self._proc is not None
                return self._proc.pid

            self._last_error = None
            try:
                proc = await asyncio.create_subprocess_exec(
                    *argv,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=cwd,
                )
            except OSError as exc:
                self._last_error = str(exc)
                raise

            self._proc = proc
            self._started_at = datetime.now(timezone.utc)
            self._reader_tasks = []
            if proc.stdout is not None:
                self._reader_tasks.append(
                    asyncio.create_task(self._read_stream(proc.stdout, "stdout"))
                )
            if proc.stderr is not None:
                self._reader_tasks.append(
                    asyncio.create_task(self._read_stream(proc.stderr, "stderr"))
                )
            self._wait_task = asyncio.create_task(self._watch_exit(proc))
            return proc.pid

    async def stop(self, timeout: float = 5.0) -> None:
        async with self._lock:
            proc = self._proc
            if proc is None or proc.returncode is not None:
                return
            try:
                proc.terminate()
            except ProcessLookupError:
                return
            try:
                await asyncio.wait_for(proc.wait(), timeout=timeout)
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
                await proc.wait()

            for task in self._reader_tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*self._reader_tasks, return_exceptions=True)
            self._reader_tasks.clear()

    async def _read_stream(
        self,
        stream: asyncio.StreamReader,
        stream_name: Literal["stdout", "stderr"],
    ) -> None:
        try:
            while True:
                raw = await stream.readline()
                if not raw:
                    break
                line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
                event = LogLineEvent(
                    timestamp=datetime.now(timezone.utc),
                    stream=stream_name,
                    line=line,
                )
                self._buffer.append(event)
                for queue in list(self._subscribers):
                    if queue.full():
                        try:
                            queue.get_nowait()
                        except asyncio.QueueEmpty:
                            pass
                    try:
                        queue.put_nowait(event)
                    except asyncio.QueueFull:
                        pass
        except asyncio.CancelledError:
            return

    async def _watch_exit(self, proc: asyncio.subprocess.Process) -> None:
        code = await proc.wait()
        if code != 0 and self._last_error is None:
            self._last_error = f"Process exited with code {code}"
        if self._on_exit is not None:
            self._on_exit(code)

    def tail_lines(self, tail: int = 100) -> list[LogLineEvent]:
        if tail <= 0:
            return []
        return list(self._buffer)[-tail:]

    async def stream_logs(self, tail: int = 100) -> AsyncIterator[LogLineEvent]:
        queue: asyncio.Queue[LogLineEvent | None] = asyncio.Queue(maxsize=500)
        self._subscribers.add(queue)
        try:
            for item in self.tail_lines(tail):
                yield item
            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item
        finally:
            self._subscribers.discard(queue)

    def close_subscribers(self) -> None:
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(None)
            except asyncio.QueueFull:
                pass


def format_sse(event: str, data_json: str) -> str:
    """Format a Server-Sent Events frame."""
    return f"event: {event}\ndata: {data_json}\n\n"
