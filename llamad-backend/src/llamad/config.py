"""Environment-driven configuration for Coordinator and GPU Node Agent."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    """Configuration for the GPU Node Agent (`/agent/v1`)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    agent_host: str = Field(default="0.0.0.0", alias="AGENT_HOST")
    agent_port: int = Field(default=9090, ge=1, le=65535, alias="AGENT_PORT")
    agent_token: str = Field(default="changeme", min_length=1, alias="AGENT_TOKEN")
    rpc_server_bin: str = Field(default="./build/bin/rpc-server", alias="RPC_SERVER_BIN")
    rpc_server_host: str = Field(default="0.0.0.0", alias="RPC_SERVER_HOST")
    rpc_server_port: int = Field(default=50052, ge=1, le=65535, alias="RPC_SERVER_PORT")
    log_buffer_size: int = Field(default=2000, ge=1, alias="LOG_BUFFER_SIZE")


class CoordinatorSettings(BaseSettings):
    """Configuration for the Cluster Coordinator (`/api/v1`)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    coordinator_host: str = Field(default="0.0.0.0", alias="COORDINATOR_HOST")
    coordinator_port: int = Field(default=8080, ge=1, le=65535, alias="COORDINATOR_PORT")
    llama_server_bin: str = Field(default="./build/bin/llama-server", alias="LLAMA_SERVER_BIN")
    rpc_server_bin: str = Field(default="./build/bin/rpc-server", alias="RPC_SERVER_BIN")
    rpc_server_host: str = Field(default="0.0.0.0", alias="RPC_SERVER_HOST")
    rpc_server_port: int = Field(default=50052, ge=1, le=65535, alias="RPC_SERVER_PORT")
    ollama_models_dir: Path = Field(
        default=Path("/usr/share/ollama/.ollama/models"),
        alias="OLLAMA_MODELS_DIR",
    )
    gguf_models_dirs: str = Field(default="", alias="GGUF_MODELS_DIRS")
    agent_token: str = Field(default="changeme", min_length=1, alias="AGENT_TOKEN")
    db_path: Path = Field(default=Path("./data/llamad.db"), alias="DB_PATH")
    poll_interval_seconds: float = Field(default=2.5, gt=0.0, alias="POLL_INTERVAL_SECONDS")
    agent_timeout_seconds: float = Field(default=5.0, gt=0.0, alias="AGENT_TIMEOUT_SECONDS")
    log_buffer_size: int = Field(default=2000, ge=1, alias="LOG_BUFFER_SIZE")

    @property
    def parsed_gguf_dirs(self) -> list[Path]:
        """Return non-empty GGUF directory paths parsed from colon-separated GGUF_MODELS_DIRS."""
        if not self.gguf_models_dirs.strip():
            return []
        return [Path(p.strip()) for p in self.gguf_models_dirs.split(":") if p.strip()]
