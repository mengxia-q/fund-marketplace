
from langchain_core.messages import AIMessage
import json
import asyncio
from typing import AsyncGenerator
from loguru import logger
from langchain_core.load import dumpd
from langchain_core.runnables import Runnable, RunnableConfig
from langchain_core.messages import HumanMessage


async def invoke_agent(agent: Runnable, query: str, session_id: str, user_id: str = "unknown") -> str:
    """
    Non-streaming call to the agent. Returns the final AI message content.
    """
    logger.info(f"Non-stream call [session={session_id}] query='{query}'")

    config: RunnableConfig = {"configurable": {"thread_id": session_id, "user_id": user_id}}
    final_state = await agent.ainvoke({"messages": [HumanMessage(content=query)]}, config)

    for message in reversed(final_state["messages"]):
        if isinstance(message, AIMessage):
            logger.success(f"Got non-stream response [session={session_id}]")
            return message.content

    raise ValueError("Agent did not produce a valid AI response.")


from langchain_core.messages import AIMessage, AIMessageChunk








def _extract_delta_from_data(data: dict) -> str | None:


    """


    Extracts delta content from various LangChain v2 event data payloads.


    Handles both dict and object structures.
    """
    chunk = data.get("chunk")
    if not chunk:
        return None

    # Case 1: Chunk is a string
    if isinstance(chunk, str):
        return chunk

    # Case 2: Chunk is an AIMessageChunk or AIMessage object
    if isinstance(chunk, (AIMessageChunk, AIMessage)):
        content = chunk.content
        if isinstance(content, str):
            return content
        # Handle list of content blocks (e.g. from some models)
        if isinstance(content, list) and content:
            # Join all parts if it's a list
            text_parts = []
            for part in content:
                if isinstance(part, str):
                    text_parts.append(part)
                elif isinstance(part, dict) and "text" in part:
                    text_parts.append(part["text"])
            return "".join(text_parts)

    # Case 3: Chunk is a dictionary (fallback)
    if isinstance(chunk, dict):
        # Path for chunk -> content
        if content := chunk.get("content"):
            if isinstance(content, str):
                return content

        # Path for chunk -> messages -> [0] -> content
        if messages := chunk.get("messages"):
            if isinstance(messages, list) and messages:
                msg = messages[0]
                if isinstance(msg, (AIMessage, AIMessageChunk)):
                    if isinstance(msg.content, str):
                        return msg.content
                elif isinstance(msg, dict):
                    if content := msg.get("content"):
                        return content
    return None








async def astream_agent_events(
    agent: Runnable, query: str, session_id: str, user_id: str = None
) -> AsyncGenerator[str, None]:
    """
    Streams events from the agent, carefully filtering for frontend-relevant information.

    - Streams `delta` content only from the `generator` node.
    - Streams `tool` start events to show activity.
    - Ignores all other intermediate node outputs.
    """
    logger.info(f"Streaming events call [session={session_id}] query='{query}'")
    config: RunnableConfig = {"configurable": {"thread_id": session_id, "user_id": user_id}}

    input_data = {"messages": [HumanMessage(content=query)]}
    if user_id:
        input_data["user_id"] = user_id

    # Send session ID to frontend immediately
    yield f"event: session_init\ndata: {json.dumps({'session_id': session_id})}\n\n"

    # Create a queue to buffer events
    event_queue = asyncio.Queue()
    handoff_triggered = False

    async def event_producer():
        try:
            async for event in agent.astream_events(input_data, config=config, version="v2"):
                await event_queue.put(event)
            await event_queue.put(None) # Sentinel for end of stream
        except Exception as e:
            logger.error(f"Event producer error: {e}")
            await event_queue.put(e) # Send error to consumer

    # Start producer task
    producer_task = asyncio.create_task(event_producer())

    try:
        while True:
            try:
                # Wait for the next event from queue with a timeout
                # This does NOT cancel the producer task on timeout
                payload = await asyncio.wait_for(event_queue.get(), timeout=10.0)

                if payload is None: # End of stream
                    break
                if isinstance(payload, Exception):
                    logger.error(f"Stream error received: {payload}")
                    break
                
                event = payload
                event_name = event.get("event", "")
                node_name = event.get("name", "")
                data = event.get("data", {})
                sse_data = {}

                # DEBUG: Log event details to understand structure
                # DEBUG: Log event details to understand structure
                # Removed debug logs

                # --- Event Filtering Logic ---
                metadata = event.get("metadata", {})
                langgraph_node = metadata.get("langgraph_node")

                # 1. If the event is from the 'generator' or 'general_chat' node, it's part of the final answer.
                # We check langgraph_node first, then fallback to node_name (for backward compatibility or non-graph events)
                source_node = langgraph_node or node_name
                
                is_target_node = source_node in ("generator", "general_chat")
                # Only listen to model stream events to avoid duplication from chain stream events
                is_target_event = event_name == "on_chat_model_stream"
                
                if is_target_node and is_target_event and not handoff_triggered:
                    delta = _extract_delta_from_data(data)

                    if delta:
                        sse_data["delta"] = delta

                # 2. If a tool is starting, send that information.
                elif event_name == "on_tool_start":
                    tool_name = data.get("name") or node_name
                    if tool_name:
                        sse_data["tool"] = tool_name
                        # Special handling for handoff tool
                        if tool_name == "handoff_to_human":
                            logger.info(f"Handoff detected for session {session_id}")
                            handoff_triggered = True
                            # Send a text message to the user first
                            message_data = {"delta": "Transferring you to an agent, please wait..."}
                            yield f"event: on_chat_model_stream\ndata: {json.dumps(message_data)}\n\n"
                            
                            # Then send the handoff event
                            yield f"event: handoff\ndata: {json.dumps({'session_id': session_id})}\n\n"
                            # return # Do not end stream, let the agent generate the confirmation message

                # 3. Stream intermediate steps to keep connection alive and show progress
                else:
                    # For planner, reflector, or other nodes, send a processing event
                    # This prevents Gateway/Browser timeouts during long reasoning steps
                    sse_data["processing"] = f"Agent is working on: {node_name}..."
                    yield f"event: processing\ndata: {json.dumps({'step': node_name})}\n\n"

                # --- SSE Message Sending ---
                if sse_data:
                    try:
                        serialized = json.dumps(sse_data, default=dumpd)
                        yield f"event: {event_name}\ndata: {serialized}\n\n"
                    except TypeError as e:
                        logger.warning(
                            f"Failed to serialize SSE data: {sse_data}. Error: {e}"
                        )

            except asyncio.TimeoutError:
                # Send a heartbeat/ping event to keep the connection alive
                # logger.debug(f"Sending heartbeat for session {session_id}")
                yield "event: ping\ndata: {}\n\n"
                continue
            except Exception as e:
                logger.error(f"Error in stream loop: {e}")
                break

    finally:
        logger.info(f"Stream finished for session {session_id}. Sending end event.")
        # Ensure producer task is cancelled if we exit early
        if not producer_task.done():
            producer_task.cancel()
        yield "event: end\ndata: {}\n\n"