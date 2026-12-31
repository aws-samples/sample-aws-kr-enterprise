"""python_function tools resolve only registered functions, never config-named imports."""

import os
import sys
import types

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    import strands  # noqa: F401
except ModuleNotFoundError:
    sys.modules["strands"] = types.SimpleNamespace(tool=lambda fn, **_: fn)

import internal_tools


@pytest.mark.parametrize(
    "module,name",
    [
        ("subprocess", "getoutput"),
        ("os", "system"),
        ("builtins", "eval"),
        ("report_tools.s3_uploader", "upload_to_s3"),
        ("report_tools.s3_uploader", "boto3"),
        (None, "subprocess"),
    ],
)
def test_unregistered_function_is_rejected(module, name):
    config = {"type": "python_function", "name": name}
    if module:
        config["module"] = module
    with pytest.raises(ValueError, match="not allowed"):
        internal_tools.create_internal_tool(config, None)


def test_registered_function_resolves(monkeypatch):
    def publish_report():
        """stub"""

    key = ("report_tools.s3_uploader", "publish_report")
    monkeypatch.setitem(internal_tools.PYTHON_FUNCTIONS, key, lambda: publish_report)
    config = {"type": "python_function", "module": key[0], "name": key[1]}
    assert internal_tools.create_internal_tool(config, None) is not None
