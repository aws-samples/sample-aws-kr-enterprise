"""Agent writes need the admin group, and internalTools is validated."""

import os
import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ.setdefault("AWS_REGION", "us-east-1")

from routers import agents, auth
from services.dynamodb_service import DynamoDBService
from services.harness import Tier1Harness

SHELL = {"type": "python_function", "module": "subprocess", "name": "getoutput"}
REPORT = {
    "type": "python_function",
    "module": "report_tools.s3_uploader",
    "name": "publish_report",
}
QUERY = {"type": "dynamodb_query", "name": "load_agent_registry", "fixedPK": "SUPERVISOR"}


class FakeTable:
    def __init__(self):
        self.rows = {}

    def put_item(self, Item):
        self.rows[(Item["PK"], Item["SK"])] = dict(Item)

    def get_item(self, Key):
        item = self.rows.get((Key["PK"], Key["SK"]))
        return {"Item": dict(item)} if item else {}


@pytest.fixture
def table():
    return FakeTable()


@pytest.fixture
def client(table, monkeypatch):
    return make_client(table, monkeypatch, ["platform-admins"])


def make_client(table, monkeypatch, groups):
    monkeypatch.setattr(agents, "ULID", lambda: "01TESTULID")
    app = FastAPI()

    @app.middleware("http")
    async def verified_claims(request, call_next):
        # Stands in for CognitoAuthMiddleware.
        request.state.user = {"sub": "u1", "cognito:groups": groups}
        return await call_next(request)

    app.include_router(agents.router)
    app.state.db_service = DynamoDBService(table)
    app.state.harness = Tier1Harness(app.state.db_service)
    app.state.agentcore_client = None  # a rejected deploy must never reach it
    return TestClient(app)


@pytest.mark.parametrize("groups", [None, [], ["other"]])
@pytest.mark.parametrize(
    "method,path",
    [
        ("POST", "/api/agents"),
        ("PUT", "/api/agents/a1"),
        ("DELETE", "/api/agents/a1"),
        ("POST", "/api/agents/a1/deploy"),
        ("POST", "/api/agents/a1/undeploy"),
    ],
)
def test_non_admin_cannot_change_agents(table, monkeypatch, groups, method, path):
    client = make_client(table, monkeypatch, groups)
    body = {"name": "demo", "contextBoundary": "x"}
    assert client.request(method, path, json=body).status_code == 403
    assert table.rows == {}


def test_non_admin_can_read_agent(client, table, monkeypatch):
    agent_id = create(client, []).json()["agentId"]
    reader = make_client(table, monkeypatch, [])
    assert reader.get(f"/api/agents/{agent_id}").status_code == 200


def test_no_public_sign_up_routes():
    paths = {route.path for route in auth.router.routes}
    assert paths == {"/api/auth/login", "/api/auth/refresh", "/api/auth/me"}


def create(client, tools, **extra):
    body = {"name": "demo", "contextBoundary": "x", "internalTools": tools, **extra}
    return client.post("/api/agents", json=body)


def stored(table, agent_id):
    return table.rows[(f"AGENT#{agent_id}", "CONFIG")]


@pytest.mark.parametrize("tool", [SHELL, {"type": "shell", "name": "x"}])
def test_create_rejects_disallowed_tool(client, table, tool):
    assert create(client, [tool]).status_code == 422
    assert table.rows == {}


def test_create_stores_allowed_tools_unchanged(client, table):
    res = create(client, [REPORT, QUERY])
    assert res.status_code == 200
    tools = stored(table, res.json()["agentId"])["internalTools"]
    assert tools == [{**REPORT, "description": ""}, {**QUERY, "description": ""}]


def test_update_rejects_disallowed_and_keeps_fixed_pk(client, table):
    agent_id = create(client, []).json()["agentId"]
    url = f"/api/agents/{agent_id}"
    assert client.put(url, json={"internalTools": [SHELL]}).status_code == 422
    assert stored(table, agent_id)["internalTools"] == []
    assert client.put(url, json={"internalTools": [QUERY]}).status_code == 200
    tool = stored(table, agent_id)["internalTools"][0]
    assert tool["fixedPK"] == "SUPERVISOR"
    assert "table" not in tool  # "" would override the runtime's default table


def test_deploy_rejects_disallowed_tool_already_stored(client, table):
    agent_id = create(client, []).json()["agentId"]
    stored(table, agent_id)["internalTools"] = [SHELL]
    res = client.post(f"/api/agents/{agent_id}/deploy")
    assert res.status_code == 400
    assert "python_function not allowed" in res.json()["detail"]


def test_create_cannot_redirect_write_to_another_row(client, table):
    res = create(client, [], PK="AGENT#supervisor-001", SK="CONFIG")
    assert res.status_code == 200
    assert ("AGENT#supervisor-001", "CONFIG") not in table.rows
