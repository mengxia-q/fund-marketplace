"""The model must not be able to choose whose data a tool reads."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.services.mcp_client import MCPClientManager
from tests.security._support import jwt_secret  # noqa: F401 (autouse fixture)
from app.tools.memory_tools import current_user_id, get_user_profile, recall_memories, save_memory


def _mcp_tool():
    return SimpleNamespace(
        name="getUserAssets",
        description="holdings",
        inputSchema={"type": "object", "properties": {"userId": {"type": "string"}}, "required": ["userId"]},
    )


def _manager():
    m = MCPClientManager("http://mcp.test/sse")
    # Each tool call opens its own MCP session through _call_tool(name, arguments).
    m._call_tool = AsyncMock(return_value=SimpleNamespace(
        content=[SimpleNamespace(type="text", text="[]")], isError=False))
    return m


def test_mcp_user_id_is_hidden_from_the_model():
    tool = _manager()._convert_to_langchain_tool(_mcp_tool())
    assert "userId" not in tool.args and "user_id" not in tool.args


@pytest.mark.asyncio
async def test_mcp_user_id_comes_from_config():
    m = _manager()
    tool = m._convert_to_langchain_tool(_mcp_tool())
    await tool.ainvoke({}, config={"configurable": {"user_id": "1"}})
    m._call_tool.assert_awaited_once_with("getUserAssets", {"userId": "1"})


@pytest.mark.asyncio
async def test_mcp_model_supplied_user_id_is_overridden():
    m = _manager()
    tool = m._convert_to_langchain_tool(_mcp_tool())
    # Even if a model emits userId (for example after a prompt injection), the server-side id wins.
    await tool.ainvoke({"userId": "2"}, config={"configurable": {"user_id": "1"}})
    assert m._call_tool.await_args.args[1]["userId"] == "1"


@pytest.mark.asyncio
async def test_mcp_without_user_fails_closed():
    m = _manager()
    tool = m._convert_to_langchain_tool(_mcp_tool())
    out = await tool.ainvoke({}, config={"configurable": {}})
    assert "no authenticated user" in out
    m._call_tool.assert_not_awaited()


@pytest.mark.parametrize("tool", [get_user_profile, save_memory, recall_memories])
def test_memory_tools_have_no_user_id_argument(tool):
    assert "user_id" not in tool.args


def test_current_user_id_fails_closed():
    assert current_user_id({"configurable": {"user_id": 5}}) == "5"
    with pytest.raises(PermissionError):
        current_user_id({"configurable": {}})


@pytest.mark.asyncio
async def test_mcp_call_that_hangs_times_out(monkeypatch):
    """A stuck MCP server must not hang the chat (the B0 deployment hung for 20+ minutes)."""
    import asyncio
    from app.services import mcp_client as mod

    async def never_returns(name, arguments):
        await asyncio.sleep(3600)

    monkeypatch.setattr(mod, "TOOL_CALL_TIMEOUT_S", 0.05)
    m = _manager()
    m._call_tool = never_returns
    tool = m._convert_to_langchain_tool(_mcp_tool())
    out = await tool.ainvoke({}, config={"configurable": {"user_id": "1"}})
    assert "did not respond in time" in out
