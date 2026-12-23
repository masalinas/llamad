"""Unit tests verifying Pydantic schemas against contracts/openapi.yaml examples."""

from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from llamad import schemas

OPENAPI_PATH = Path("/home/simur/git/llamad/llamad-store/contracts/openapi.yaml")

SCHEMA_MAP = {
    "ErrorEnvelope": schemas.ErrorEnvelope,
    "RpcStatus": schemas.RpcStatus,
    "GpuTelemetry": schemas.GpuTelemetry,
    "Node": schemas.Node,
    "CreateNodeRequest": schemas.CreateNodeRequest,
    "LogLineEvent": schemas.LogLineEvent,
    "ModelVramEstimate": schemas.ModelVramEstimate,
    "Model": schemas.Model,
    "DeploymentNodeSplit": schemas.DeploymentNodeSplit,
    "CreateDeploymentRequest": schemas.CreateDeploymentRequest,
    "PreviewCommandResponse": schemas.PreviewCommandResponse,
    "Deployment": schemas.Deployment,
    "PresetInput": schemas.PresetInput,
    "Preset": schemas.Preset,
    "NodeMetricsEvent": schemas.NodeMetricsEvent,
    "NodeRpcStatusEvent": schemas.NodeRpcStatusEvent,
    "DeploymentStatusEvent": schemas.DeploymentStatusEvent,
}


def test_openapi_examples_validate_with_pydantic():
    doc = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
    comp_schemas = doc["components"]["schemas"]
    for name, model_cls in SCHEMA_MAP.items():
        example = comp_schemas[name]["example"]
        parsed = model_cls.model_validate(example)
        dumped = parsed.model_dump(mode="json")
        assert isinstance(dumped, dict)


def test_schema_validation_rejects_invalid_values():
    with pytest.raises(ValidationError):
        schemas.CreateNodeRequest(
            name="bad",
            host="localhost",
            agentPort=70000,
            rpcPort=50052,
            isLocal=True,
        )

    with pytest.raises(ValidationError):
        schemas.DeploymentNodeSplit(nodeId="node-1", tensorSplit=0)
