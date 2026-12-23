"""Pydantic v2 schemas matching contracts/openapi.yaml and /agent/v1."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ErrorDetail(StrictModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorEnvelope(StrictModel):
    error: ErrorDetail


RpcProcessState = Literal["running", "stopped", "starting", "error", "unknown"]


class RpcStatus(StrictModel):
    status: RpcProcessState
    pid: int | None = Field(default=None, ge=1)
    startedAt: datetime | None = None
    errorMessage: str | None = None


class GpuTelemetry(StrictModel):
    index: int = Field(ge=0)
    name: str
    vramTotalMb: int = Field(ge=0)
    vramUsedMb: int = Field(ge=0)
    vramFreeMb: int = Field(ge=0)
    temperatureC: float
    utilizationPct: float = Field(ge=0, le=100)


NodeConnectivityStatus = Literal["online", "offline", "degraded", "unknown"]


class Node(StrictModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    host: str = Field(min_length=1)
    agentPort: int = Field(ge=1, le=65535)
    rpcPort: int = Field(ge=1, le=65535)
    isLocal: bool
    status: NodeConnectivityStatus
    rpc: RpcStatus
    gpus: list[GpuTelemetry] = Field(default_factory=list)


class CreateNodeRequest(StrictModel):
    name: str = Field(min_length=1)
    host: str = Field(min_length=1)
    agentPort: int = Field(ge=1, le=65535)
    rpcPort: int = Field(ge=1, le=65535)
    isLocal: bool


class LogLineEvent(StrictModel):
    timestamp: datetime
    stream: Literal["stdout", "stderr"]
    line: str


ModelSource = Literal["ollama", "gguf"]
ModelVramEstimateMethod = Literal["gguf", "heuristic"]
SplitMode = Literal["none", "layer", "row"]
FlashAttentionMode = Literal["on", "off", "auto"]
KvCacheType = Literal["f32", "f16", "bf16", "q8_0", "q4_0", "q4_1", "iq4_nl", "q5_0", "q5_1"]


class ModelVramEstimate(StrictModel):
    weightsBytes: int = Field(ge=0)
    kvCacheBytes: int = Field(ge=0)
    overheadBytes: int = Field(ge=0)
    contextSize: int = Field(ge=128)
    kvCacheType: KvCacheType
    method: ModelVramEstimateMethod


class Model(StrictModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    source: ModelSource
    path: str = Field(min_length=1)
    sizeBytes: int = Field(ge=0)
    quantization: str | None = None
    estimatedVramBytes: int = Field(ge=0)
    vramEstimate: ModelVramEstimate


class DeploymentNodeSplit(StrictModel):
    nodeId: str = Field(min_length=1)
    tensorSplit: float = Field(gt=0)


class CreateDeploymentRequest(StrictModel):
    name: str = Field(min_length=1)
    modelPath: str = Field(min_length=1)
    host: str = Field(min_length=1)
    port: int = Field(ge=1, le=65535)
    splitMode: SplitMode
    gpuLayers: int = Field(ge=0)
    contextSize: int = Field(ge=128)
    flashAttention: FlashAttentionMode
    cacheTypeK: KvCacheType
    cacheTypeV: KvCacheType
    nodes: list[DeploymentNodeSplit] = Field(min_length=1)
    extraArgs: list[str] = Field(default_factory=list)


class PreviewCommandResponse(StrictModel):
    command: str
    args: list[str] = Field(min_length=1)


DeploymentStatus = Literal["starting", "loading_model", "running", "stopping", "stopped", "error"]


class Deployment(StrictModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    status: DeploymentStatus
    pid: int | None = Field(default=None, ge=1)
    endpointUrl: str | None = None
    command: str
    args: list[str]
    config: CreateDeploymentRequest
    createdAt: datetime
    startedAt: datetime | None = None
    stoppedAt: datetime | None = None
    errorMessage: str | None = None


class PresetInput(StrictModel):
    name: str = Field(min_length=1)
    description: str | None = None
    config: CreateDeploymentRequest


class Preset(StrictModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str | None = None
    config: CreateDeploymentRequest
    createdAt: datetime
    updatedAt: datetime


class NodeMetricsEvent(StrictModel):
    nodeId: str = Field(min_length=1)
    status: NodeConnectivityStatus
    timestamp: datetime
    gpus: list[GpuTelemetry] = Field(default_factory=list)


class NodeRpcStatusEvent(StrictModel):
    nodeId: str = Field(min_length=1)
    timestamp: datetime
    rpc: RpcStatus


class DeploymentStatusEvent(StrictModel):
    deploymentId: str = Field(min_length=1)
    status: DeploymentStatus
    pid: int | None = Field(default=None, ge=1)
    timestamp: datetime
    errorMessage: str | None = None


class AgentStatusResponse(StrictModel):
    """Internal response schema for `GET /agent/v1/status`."""

    rpc: RpcStatus
    gpus: list[GpuTelemetry] = Field(default_factory=list)
