"""Unit tests for CoordinatorSettings and AgentSettings."""

from pathlib import Path

from llamad.config import AgentSettings, CoordinatorSettings


def test_agent_settings_defaults(monkeypatch):
    for key in ("AGENT_HOST", "AGENT_PORT", "AGENT_TOKEN", "RPC_SERVER_BIN", "RPC_SERVER_HOST", "RPC_SERVER_PORT"):
        monkeypatch.delenv(key, raising=False)

    settings = AgentSettings(_env_file=None)
    assert settings.agent_host == "0.0.0.0"
    assert settings.agent_port == 9090
    assert settings.rpc_server_port == 50052
    assert settings.rpc_server_bin == "./build/bin/rpc-server"


def test_agent_settings_env_overrides(monkeypatch):
    monkeypatch.setenv("AGENT_PORT", "9191")
    monkeypatch.setenv("AGENT_TOKEN", "super-secret")
    monkeypatch.setenv("RPC_SERVER_BIN", "/usr/local/bin/rpc-server")
    monkeypatch.setenv("RPC_SERVER_PORT", "50055")

    settings = AgentSettings(_env_file=None)
    assert settings.agent_port == 9191
    assert settings.agent_token == "super-secret"
    assert settings.rpc_server_bin == "/usr/local/bin/rpc-server"
    assert settings.rpc_server_port == 50055


def test_coordinator_settings_defaults_and_overrides(monkeypatch):
    monkeypatch.setenv("LLAMA_SERVER_BIN", "/opt/llama/llama-server")
    monkeypatch.setenv("OLLAMA_MODELS_DIR", "/tmp/ollama")
    monkeypatch.setenv("GGUF_MODELS_DIRS", "/data/gguf1:/data/gguf2:")
    monkeypatch.setenv("DB_PATH", "/tmp/test.db")
    monkeypatch.setenv("POLL_INTERVAL_SECONDS", "1.5")

    settings = CoordinatorSettings(_env_file=None)
    assert settings.llama_server_bin == "/opt/llama/llama-server"
    assert settings.ollama_models_dir == Path("/tmp/ollama")
    assert settings.parsed_gguf_dirs == [Path("/data/gguf1"), Path("/data/gguf2")]
    assert settings.db_path == Path("/tmp/test.db")
    assert settings.poll_interval_seconds == 1.5
