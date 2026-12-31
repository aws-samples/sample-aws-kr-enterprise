"""toolFilter must reach Strands under a key it honors and match gateway names."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

pytest.importorskip("strands")
pytest.importorskip("mcp")

from types import SimpleNamespace

from strands.tools.mcp import MCPClient

from mcp_connector import _tool_filters


def exposed(tool_filter, names):
    filters = _tool_filters(tool_filter)
    client = MCPClient(lambda: None, tool_filters=filters)
    tools = [SimpleNamespace(mcp_tool=SimpleNamespace(name=n), tool_name=n) for n in names]
    return [
        t.tool_name for t in tools if client._should_include_tool_with_filters(t, filters)
    ]


NAMES = ["cw-target___get_metric_data", "cw-target___get_metric_data_x", "core___call_aws"]


def test_list_exposes_only_named_tools():
    assert exposed(["get_metric_data"], NAMES) == ["cw-target___get_metric_data"]


def test_all_exposes_everything():
    assert exposed("all", NAMES) == NAMES


def test_empty_list_exposes_nothing():
    assert exposed([], NAMES) == []
