"""The chat stream must always end, and never with an empty reply (both failed in the B0 deployment)."""
import asyncio
import json

import pytest
from langchain_core.messages import AIMessage

from app.services import agent_service


def deltas(chunks):
    out = []
    for c in chunks:
        for line in c.splitlines():
            if line.startswith("data: "):
                d = json.loads(line[6:])
                if isinstance(d, dict) and "delta" in d:
                    out.append(d["delta"])
    return out


class FakeAgent:
    def __init__(self, events, hang=False):
        self.events, self.hang = events, hang

    async def astream_events(self, *args, **kwargs):
        for e in self.events:
            yield e
        if self.hang:
            await asyncio.sleep(3600)


async def collect(agent):
    return [c async for c in agent_service.astream_agent_events(agent, "q", "s1", user_id="1")]


@pytest.mark.asyncio
async def test_unstreamed_fallback_answer_is_sent():
    # The generator caught a model error and returned a message without streaming any tokens.
    fallback = AIMessage(content="I apologize, but I encountered an error.")
    agent = FakeAgent([{"event": "on_chain_end", "name": "generator", "metadata": {},
                        "data": {"output": {"messages": [fallback]}}}])
    chunks = await collect(agent)
    assert deltas(chunks) == ["I apologize, but I encountered an error."]
    assert chunks[-1].startswith("event: end")


@pytest.mark.asyncio
async def test_empty_run_gets_an_apology():
    chunks = await collect(FakeAgent([]))
    assert deltas(chunks) == [agent_service.FALLBACK_TEXT]


@pytest.mark.asyncio
async def test_hanging_agent_is_cut_off(monkeypatch):
    monkeypatch.setattr(agent_service, "STREAM_TIMEOUT_S", 0.2)
    real_wait_for = asyncio.wait_for
    # Shorten the 10 s keep-alive wait so the test runs fast.
    monkeypatch.setattr(agent_service.asyncio, "wait_for", lambda aw, timeout: real_wait_for(aw, 0.05))
    chunks = await real_wait_for(collect(FakeAgent([], hang=True)), 5)
    assert deltas(chunks) == [agent_service.FALLBACK_TEXT]
    assert chunks[-1].startswith("event: end")


def test_planner_direct_answer_is_reused_without_a_model_call():
    """Gemini rejects a request that ends with a model turn, so the generator must not call it then."""
    from app.agents.basic_agent import generate_answer_node
    from langchain_core.messages import HumanMessage

    class NoCallLLM:
        def __or__(self, other):
            raise AssertionError("the model must not be called")

    state = {"messages": [HumanMessage("hi"), AIMessage(content="I can't give investment advice.")], "output_mode": "report"}
    out = generate_answer_node(state, llm=NoCallLLM())
    text = out["messages"][0].content
    assert text.startswith("I can't give investment advice.")
    assert "Source: general explanation" in text  # no platform data or document was used


@pytest.mark.asyncio
async def test_footnotes_added_after_streaming_are_sent():
    # The model streamed its answer; the generator then appended footnotes and the disclaimer.
    final = AIMessage(content="Revenue was $4.3 billion [1].\n\nSources:\n\n[1] AMD update\n\nThis is not financial advice.")
    events = [{"event": "on_chat_model_stream", "name": "model", "metadata": {"langgraph_node": "generator"},
               "data": {"chunk": AIMessage(content="Revenue was $4.3 billion [1].")}},
              {"event": "on_chain_end", "name": "generator", "metadata": {},
               "data": {"output": {"messages": [final]}}}]
    out = "".join(deltas(await collect(FakeAgent(events))))
    assert out == final.content


@pytest.mark.asyncio
async def test_model_tokens_are_never_forwarded_only_the_checked_answer():
    # The model streamed a first attempt, failed and was retried; then the answer node checked the
    # answer. The client must see only the final, checked answer, once.
    final = AIMessage(content="Revenue was $8.5 billion [1].\n\nSources:\n\n[1] AMD update")
    events = [{"event": "on_chain_start", "name": "generator", "metadata": {}, "data": {}},
              {"event": "on_chat_model_stream", "name": "model", "metadata": {"langgraph_node": "generator"},
               "data": {"chunk": AIMessage(content="Revenue was $8.")}},
              {"event": "on_chat_model_stream", "name": "model", "metadata": {"langgraph_node": "generator"},
               "data": {"chunk": AIMessage(content="You should buy AMD.")}},
              {"event": "on_chain_end", "name": "generator", "metadata": {},
               "data": {"output": {"messages": [final]}}}]
    chunks = await collect(FakeAgent(events))
    assert deltas(chunks) == [final.content]
    assert not any("You should buy" in c for c in chunks)


@pytest.mark.asyncio
async def test_checking_event_comes_before_the_answer():
    final = AIMessage(content="Hello! How can I help?")
    events = [{"event": "on_chain_start", "name": "general_chat", "metadata": {}, "data": {}},
              {"event": "on_chain_end", "name": "general_chat", "metadata": {},
               "data": {"output": {"messages": [final]}}}]
    chunks = await collect(FakeAgent(events))
    kinds = [c.split("\n", 1)[0] for c in chunks]
    assert kinds.index("event: checking") < kinds.index("event: on_chat_model_stream")
    assert kinds.count("event: checking") == 1
