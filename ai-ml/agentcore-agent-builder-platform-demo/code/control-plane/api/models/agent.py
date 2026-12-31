"""Pydantic models for Agent Config, Card, Runtime. Spec Section 5.1."""

from pydantic import BaseModel, model_validator
from typing import Literal, Optional


class GatewayBinding(BaseModel):
    gatewayId: str
    toolFilter: str | list[str] = "all"


class Delegation(BaseModel):
    targetAgent: str
    purpose: str
    scope: list[str] = []
    condition: str = "always"
    timeout: int = 60


class EvaluatorConfig(BaseModel):
    enabled: bool = False
    criteria: str = ""


class HarnessConfig(BaseModel):
    preHooks: list[str] = []
    postHooks: list[str] = []
    hitlActions: list[str] = []
    evaluator: EvaluatorConfig = EvaluatorConfig()


# (module, name) pairs a `python_function` tool may use. Keep in sync with
# PYTHON_FUNCTIONS in code/agent-runtime/internal_tools/__init__.py, which is the
# enforcement point; this copy rejects a bad config before it is stored.
ALLOWED_PYTHON_FUNCTIONS = {("report_tools.s3_uploader", "publish_report")}


class InternalToolConfig(BaseModel):
    name: str
    description: str = ""
    type: Literal[
        "dynamodb_query",
        "dynamodb_get",
        "dynamodb_put",
        "agent_invoke",
        "scoped_agent_invoke",
        "python_function",
    ]
    # Optional keys default to None so exclude_none drops them when stored; the
    # runtime applies its own defaults only when a key is absent.
    table: Optional[str] = None
    module: Optional[str] = None
    index: Optional[str] = None
    fixedPK: Optional[str] = None
    targetAgent: Optional[str] = None

    @model_validator(mode="after")
    def _check_python_function(self):
        if (
            self.type == "python_function"
            and (self.module, self.name) not in ALLOWED_PYTHON_FUNCTIONS
        ):
            raise ValueError(f"python_function not allowed: {self.module}.{self.name}")
        return self


class TriggerConfig(BaseModel):
    """Declares how an agent is intended to be invoked.

    Honesty note: only ``type == "chat"`` is actually wired end-to-end. The
    platform does NOT provision a per-agent scheduler or event rule, so
    ``cron``/``pattern``/``source`` are advisory metadata only — nothing in the
    control plane consumes them, and the single alarm endpoint
    (/api/events/alarm) routes to incident-agent-001 regardless of these
    fields. They are persisted for display/future use, not enforced.
    """

    type: str
    source: str = ""
    pattern: dict = {}
    cron: str = ""
    description: str = ""


class AgentConfig(BaseModel):
    agentId: str
    name: str
    contextBoundary: str
    # MODEL contract: `model` is a bare inference-profile string (never an
    # object); `maxTokens` is a top-level int consumed by the runtime.
    model: str = "global.anthropic.claude-sonnet-4-6"
    maxTokens: int = 32768
    systemPrompt: str = ""
    gateways: list[GatewayBinding] = []
    delegations: list[Delegation] = []
    harness: HarnessConfig = HarnessConfig()
    triggers: list[TriggerConfig] = []
    internalTools: list[InternalToolConfig] = []
    createdBy: str = ""
    version: int = 1
    metadata: dict = {}


class AgentCard(BaseModel):
    agentId: str
    name: str
    description: str
    capabilities: list[str] = []
    status: str = "active"
    delegatesTo: list[str] = []
    contextBoundary: str = ""
    model: str = ""
    owner: str = ""


class AgentRuntime(BaseModel):
    agentId: str
    runtimeArn: str = ""
    status: str = "provisioning"
    createdAt: str = ""
    version: int = 1


class AgentCreateRequest(BaseModel):
    name: str
    contextBoundary: str
    model: str = "global.anthropic.claude-sonnet-4-6"
    maxTokens: int = 32768
    systemPrompt: str = ""
    gateways: list[dict] = []
    delegations: list[dict] = []
    harness: dict = {}
    triggers: list[dict] = []
    internalTools: list[InternalToolConfig] = []
    metadata: dict = {}

    model_config = {"extra": "allow"}


class AgentUpdateRequest(BaseModel):
    name: Optional[str] = None
    contextBoundary: Optional[str] = None
    model: Optional[str] = None
    maxTokens: Optional[int] = None
    systemPrompt: Optional[str] = None
    gateways: Optional[list[GatewayBinding]] = None
    delegations: Optional[list[Delegation]] = None
    harness: Optional[HarnessConfig] = None
    triggers: Optional[list[TriggerConfig]] = None
    internalTools: Optional[list[InternalToolConfig]] = None
    metadata: Optional[dict] = None
