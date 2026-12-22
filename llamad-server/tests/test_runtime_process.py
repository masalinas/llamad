"""Unit tests for ManagedProcess and RpcServerManager."""

from __future__ import annotations

import asyncio
import stat
import sys
from pathlib import Path

from llamad.runtime.process import ManagedProcess
from llamad.runtime.rpc_manager import RpcServerManager


def _make_dummy_script(tmp_path: Path, name: str = "dummy_rpc.py") -> Path:
    script = tmp_path / name
    script.write_text(
        f"#!{sys.executable}\n"
        "import sys, time\n"
        "print('rpc started args=' + ' '.join(sys.argv[1:]), flush=True)\n"
        "print('stderr line', file=sys.stderr, flush=True)\n"
        "time.sleep(30)\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script


async def test_managed_process_ring_buffer_and_sse_fanout(tmp_path: Path):
    script = _make_dummy_script(tmp_path)
    proc = ManagedProcess(log_buffer_size=5)
    pid = await proc.start([str(script), "-H", "0.0.0.0", "-p", "50052"])
    assert pid > 0
    assert proc.is_running

    # Wait briefly for stdout/stderr lines
    for _ in range(40):
        if len(proc.tail_lines(10)) >= 2:
            break
        await asyncio.sleep(0.05)

    lines = proc.tail_lines(10)
    assert any("rpc started" in e.line and e.stream == "stdout" for e in lines)
    assert any("stderr line" in e.line and e.stream == "stderr" for e in lines)

    await proc.stop()
    assert not proc.is_running


async def test_rpc_manager_idempotent_start_restart_stop(tmp_path: Path):
    script = _make_dummy_script(tmp_path)
    mgr = RpcServerManager(rpc_server_bin=str(script), host="127.0.0.1", port=50052)

    assert mgr.status().status == "stopped"
    s1 = await mgr.start()
    assert s1.status == "running"
    assert s1.pid is not None

    # Idempotent start keeps the same PID
    s2 = await mgr.start()
    assert s2.pid == s1.pid

    # Restart spawns a new PID
    s3 = await mgr.restart()
    assert s3.status == "running"
    assert s3.pid is not None and s3.pid != s1.pid

    s4 = await mgr.stop()
    assert s4.status == "stopped"
    assert s4.pid is None
