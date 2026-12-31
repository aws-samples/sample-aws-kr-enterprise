"""Deleting a runtime must use the runtime ID, not the ARN."""

import os
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ.setdefault("AWS_REGION", "us-east-1")

from services.agentcore_client import AgentCoreClient


def test_delete_uses_runtime_id():
    client = AgentCoreClient()
    client.control_client = MagicMock()
    client.delete_runtime(
        "arn:aws:bedrock-agentcore:us-east-1:111122223333:runtime/demo-AbC123"
    )
    client.control_client.delete_agent_runtime.assert_called_once_with(
        agentRuntimeId="demo-AbC123"
    )
