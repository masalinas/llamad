"""CLI entrypoints for running the llamad coordinator and GPU node agent."""

from __future__ import annotations

import argparse
import sys

import uvicorn

from llamad.config import AgentSettings, CoordinatorSettings


def run_coordinator(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the llamad coordinator API server.")
    parser.add_argument("--host", default=None, help="Bind host (overrides COORDINATOR_HOST)")
    parser.add_argument("--port", type=int, default=None, help="Bind port (overrides COORDINATOR_PORT)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    args = parser.parse_args(argv)

    settings = CoordinatorSettings()
    uvicorn.run(
        "llamad.coordinator.app:create_coordinator_app",
        factory=True,
        host=args.host or settings.coordinator_host,
        port=args.port or settings.coordinator_port,
        reload=args.reload,
    )


def run_agent(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the llamad GPU node agent server.")
    parser.add_argument("--host", default=None, help="Bind host (overrides AGENT_HOST)")
    parser.add_argument("--port", type=int, default=None, help="Bind port (overrides AGENT_PORT)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    args = parser.parse_args(argv)

    settings = AgentSettings()
    uvicorn.run(
        "llamad.agent.app:create_agent_app",
        factory=True,
        host=args.host or settings.agent_host,
        port=args.port or settings.agent_port,
        reload=args.reload,
    )


def main(argv: list[str] | None = None) -> None:
    raw = sys.argv[1:] if argv is None else argv
    if not raw or raw[0] not in {"coordinator", "agent"}:
        print("Usage: llamad {coordinator|agent} [--host HOST] [--port PORT] [--reload]", file=sys.stderr)
        raise SystemExit(2)
    cmd, rest = raw[0], raw[1:]
    if cmd == "coordinator":
        run_coordinator(rest)
    else:
        run_agent(rest)
