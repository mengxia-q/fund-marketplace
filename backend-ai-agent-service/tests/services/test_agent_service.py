import pytest
from unittest.mock import AsyncMock, MagicMock
from langchain_core.messages import HumanMessage, AIMessage
from app.services.agent_service import invoke_agent, astream_agent_events

pytestmark = pytest.mark.asyncio

async def test_invoke_agent_success():
    # Mock a LangChain Runnable agent
    mock_agent = AsyncMock()
    
    # Simulate a successful ainvoke returning a state dict with messages
    mock_agent.ainvoke.return_value = {
        "messages": [
            HumanMessage(content="Hello AI"),
            AIMessage(content="Hello Human")
        ]
    }

    result = await invoke_agent(mock_agent, "Hello AI", "sess-1", "user-1")

    assert result == "Hello Human"
    mock_agent.ainvoke.assert_called_once()
    
    # Verify the arguments passed to ainvoke
    call_args = mock_agent.ainvoke.call_args[0]
    state_input = call_args[0]
    config_input = call_args[1]
    
    assert state_input["messages"][0].content == "Hello AI"
    assert config_input["configurable"]["thread_id"] == "sess-1"

async def test_invoke_agent_no_ai_message():
    # Mock a LangChain Runnable agent returning no AIMessage
    mock_agent = AsyncMock()
    mock_agent.ainvoke.return_value = {
        "messages": [
            HumanMessage(content="Hello AI")
        ]
    }

    with pytest.raises(ValueError) as excinfo:
        await invoke_agent(mock_agent, "Hello AI", "sess-1", "user-1")

    assert "did not produce a valid AI response" in str(excinfo.value)

async def test_astream_agent_events():
    mock_agent = AsyncMock()
    
    # Mock astream_events to yield some simulated events
    async def mock_astream_events(*args, **kwargs):
        # Tool start
        yield {"event": "on_tool_start", "name": "retrieve_from_reports", "data": {"name": "retrieve_from_reports"}}
        # Model streaming
        yield {
            "event": "on_chat_model_stream", 
            "metadata": {"langgraph_node": "generator"},
            "data": {"chunk": "Stock price is"}
        }
        yield {
            "event": "on_chat_model_stream", 
            "metadata": {"langgraph_node": "generator"},
            "data": {"chunk": " $100"}
        }
        # The answer node's checked output
        yield {"event": "on_chain_end", "name": "generator", "metadata": {},
               "data": {"output": {"messages": [AIMessage(content="Fund NAV is $1.42")]}}}

    mock_agent.astream_events = mock_astream_events

    events = []
    async for e in astream_agent_events(mock_agent, "What is stock price", "sess-1"):
        events.append(e)

    # Verify we got the init event, tool event, stream events, and end event
    assert len(events) == 4  # init, tool, answer, end
    assert "event: session_init" in events[0]
    
    tool_events = [e for e in events if "on_tool_start" in e]
    assert len(tool_events) == 1
    assert "retrieve_from_reports" in tool_events[0]
    
    # Raw model tokens are not forwarded; the checked answer is sent once.
    model_events = [e for e in events if "on_chat_model_stream" in e]
    assert len(model_events) == 1
    assert "Fund NAV is $1.42" in model_events[0]
    assert not any("Stock price is" in e for e in events)

    assert "event: end" in events[-1]
