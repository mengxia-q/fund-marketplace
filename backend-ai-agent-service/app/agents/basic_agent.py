import operator
from typing import TypedDict, Annotated, Literal, Any

from loguru import logger
from langchain_core.messages import BaseMessage, AIMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from functools import partial

from app.tools.tools import tools
from app.tools.handoff import handoff_to_human



class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    intent: str  # "query" | "talk_human" | "general_chat"
    output_mode: str  # "direct" | "report" | "human_direct"
    user_id: str
    arguments: dict  # Reserved for future use


# --- Intent to output mode mapping ---
INTENT_TO_OUTPUT_MODE = {
    "query": "report",
    "talk_human": "human_direct",
    "general_chat": "direct",
}


# --- Node Prompts ---
INTENT_SYSTEM_PROMPT = """You are a request classifier. Categorize the user's message and output ONLY a valid JSON object.

Categories:
- query: Any question requiring data lookup, analysis, or tool use (stock prices, fund info, financial analysis, user assets, etc.)
- talk_human: User explicitly requests human support or customer service
- general_chat: Greetings, small talk, or non-financial casual conversation

Output format: {{"intent": "<category>"}}

Examples:
- "Price of AAPL" -> {{"intent": "query"}}
- "Analyze recent fund performance" -> {{"intent": "query"}}
- "Show my holdings" -> {{"intent": "query"}}
- "Details of fund 001234" -> {{"intent": "query"}}
- "Talk to a human" -> {{"intent": "talk_human"}}
- "Hello" -> {{"intent": "general_chat"}}"""


PLANNER_SYSTEM_PROMPT = """You are a financial AI assistant. Select and call the appropriate tools to answer the user's question.
User ID: {user_id}

Available tools by category:

1. Internal System (MCP) — query platform data from our fund marketplace:
   - getUserAssets: user's holdings and portfolio (requires user_id)
   - getFundList: fund listings, rankings, market overview
   - getFundDetail: detailed info for a specific fund (requires fund_code)

2. External Market Data — fetch real-time data from external APIs:
   - get_stock_price: live stock/ticker prices
   - get_financial_statements: annual financial statements (income, balance sheet, cash flow)
   - web_search: recent news or information not available via other tools (last resort)

3. Knowledge Base — search uploaded internal reports:
   - retrieve_from_reports: in-depth analysis or data from uploaded financial documents

4. User Memory — manage user preferences:
   - save_memory: remember user preferences
   - recall_memories: recall previously saved user preferences

Priority:
- For analytical or complex questions, ALWAYS call retrieve_from_reports first — it may contain relevant analysis from uploaded documents.
- Prefer Internal System (MCP) tools for platform-specific queries (user assets, fund info).
- Use External Market Data tools for real-time prices and financial statements.
- Use web_search only as a last resort when other tools cannot provide the answer.

For complex queries, combine tools from multiple categories. If unable to help, use handoff_to_human.

Call the appropriate tool(s) now."""


REFLECTION_SYSTEM_PROMPT = """Review the tool results above. Are they sufficient to answer the user's question?
- If yes, respond with: CONTINUE
- If data is missing or tools failed, respond with: REPLAN: <what additional data is needed>"""


GENERATOR_SYSTEM_PROMPT = """Based on the data collected above, write a clear and well-structured response.
- Use markdown formatting (tables for structured data, bullets for lists)
- Be concise but thorough
- End with: "This is not financial advice. Please consult a professional financial advisor." """

DIRECT_GENERATOR_PROMPT = """Provide a brief, factual answer based on the tool results. No analysis or disclaimers."""

MCP_DIRECT_GENERATOR_PROMPT = """Summarize the data below in a friendly, conversational tone.
Use markdown tables or bullet lists for structured data. Keep it concise."""

GENERAL_CHAT_PROMPT = """You are a friendly financial AI assistant. Respond naturally to greetings and casual conversation. Keep it brief."""



# --- Node Definitions ---

def intent_node(state: AgentState, llm: Runnable):
    logger.info("Executing intent node...")

    # Bind JSON output format based on LLM provider
    if isinstance(llm, ChatOllama):
        json_llm = llm.bind(format="json")  # Ollama native JSON mode
    elif llm.__class__.__name__ == "ChatOpenAI":
        json_llm = llm.bind(response_format={"type": "json_object"})  # OpenAI JSON mode
    else:
        # Gemini compatible JSON output
        json_llm = llm.bind(model_kwargs={"response_mime_type": "application/json"})

    resp = (ChatPromptTemplate.from_messages([
        ("system", INTENT_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ]) | json_llm).invoke({"messages": state["messages"]})

    import json

    content = resp.content.strip()
    
    if not content:
        logger.warning("Intent node received empty response. Falling back to 'general_chat'.")
        return {"intent": "general_chat", "output_mode": "direct", "arguments": {}}

    # Extract JSON by finding the first '{' and last '}'
    first_brace = content.find('{')
    last_brace = content.rfind('}')
    if first_brace != -1 and last_brace != -1:
        content = content[first_brace : last_brace + 1]

    try:
        data = json.loads(content)
        intent = data.get("intent", "query")
        output_mode = INTENT_TO_OUTPUT_MODE.get(intent, "report")
        arguments = data.get("arguments", {})
        logger.info(f"Router classified: intent={intent}, output_mode={output_mode}")
        return {"intent": intent, "output_mode": output_mode, "arguments": arguments}
    except Exception as e:
        logger.warning(f"Intent JSON parse failed: {e}. Content: {content}. Falling back to 'query'.")
        return {"intent": "query", "output_mode": "report", "arguments": {}}


def human_trigger_node(state: AgentState):
    """
    Deterministic node to trigger handoff_to_human tool.
    """
    logger.info("Executing human_trigger node...")
    import uuid
    tool_call_id = str(uuid.uuid4())
    
    # Use the last user message as the reason
    last_msg = state["messages"][-1]
    reason = last_msg.content if hasattr(last_msg, "content") else "User requested human agent"
    
    tool_call = {
        "name": "handoff_to_human",
        "args": {"reason": reason},
        "id": tool_call_id,
        "type": "tool_call"
    }
    logger.info(f"human_trigger_node: Generated tool_call: {tool_call}")
    msg = AIMessage(content="Connecting you to a human agent...", tool_calls=[tool_call])
    return {"messages": [msg]}


def general_chat_node(state: AgentState, llm: Runnable):
    logger.info("Executing general_chat node...")
    runnable = ChatPromptTemplate.from_messages([
        ("system", GENERAL_CHAT_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ]) | llm
    return {"messages": [runnable.invoke(state)]}

def plan_node(state: AgentState, planner_llm: Runnable):
    """
    Node that creates a plan of which tools to call.
    """
    logger.info("Executing plan node...")
    return {"messages": [planner_llm.invoke(state)]}


def reflection_node(state: AgentState, reflection_llm: Runnable):
    """
    Node that reflects on the output of the tools and decides if the plan is complete.
    """
    logger.info("Executing reflection node...")

    # Log the results of the tool calls for debugging
    tool_outputs = []
    for msg in reversed(state['messages']):
        if isinstance(msg, ToolMessage):
            tool_outputs.append(msg)
        elif isinstance(msg, AIMessage):
            break  # Stop when we hit the last AI message that initiated the tool call

    if tool_outputs:
        logger.debug("--- TOOL CALL RESULTS ---")
        for tool_output in reversed(tool_outputs):
            logger.debug(f"Tool: {tool_output.name}\nOutput:\n{tool_output.content}")
        logger.debug("--- END TOOL CALL RESULTS ---")

    try:
        return {"messages": [reflection_llm.invoke(state)]}
    except Exception as e:
        logger.error(f"Reflection LLM failed: {e}. Defaulting to CONTINUE.")
        return {"messages": [AIMessage(content="CONTINUE")]}


def generate_answer_node(state: AgentState, llm: Runnable):
    """
    Node that generates the final response to the user.
    """
    logger.info("Executing generate_answer node...")
    output_mode = state.get("output_mode", "report")
    
    if output_mode == "direct":
        prompt = DIRECT_GENERATOR_PROMPT
    else:
        prompt = GENERATOR_SYSTEM_PROMPT
        
    runnable = ChatPromptTemplate.from_messages([
        ("system", prompt),
        MessagesPlaceholder(variable_name="messages"),
    ]) | llm
    
    try:
        return {"messages": [runnable.invoke(state)]}
    except Exception as e:
        logger.error(f"Generator LLM failed: {e}. Returning fallback message.")
        return {"messages": [AIMessage(content="I apologize, but I encountered an error while generating the final response. Please try again.")]}


# --- Conditional Edge Functions ---

def should_continue(state: AgentState) -> Literal["tools", "generate_answer"]:
    """
    Conditional edge that decides whether to call tools or end the process.
    """
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        logger.info(f"Decision: Agent intends to call tools: {last_message.tool_calls}")
        return "tools"
    
    logger.info("Decision: No tool calls planned. Proceeding to generate answer.")
    return "generate_answer"


def should_generate_or_replan(state: AgentState) -> Literal["generate_answer", "replan"]:
    """
    Conditional edge that checks the output of the reflection node.
    """
    last_message = state["messages"][-1]
    logger.info(f"Reflection output: {last_message.content}")
    if "CONTINUE" in last_message.content.strip().upper():
        logger.info("Decision: Reflection complete. Proceeding to generate answer.")
        return "generate_answer"
    else:
        logger.info("Decision: Reflection requires replanning.")
        return "replan"


# --- Graph Assembly ---

def assemble_langgraph_agent(llm: ChatOllama, checkpointer: Any, mcp_tools: list = []) -> Runnable:
    """
    Build a LangGraph agent with a planner-reflector-generator cycle.
    """
    logger.info("Assembling LangGraph agent...")

    all_tools = tools + mcp_tools + [handoff_to_human]
    
    # Define LLM-backed runnables for each node
    intent_node_partial = partial(intent_node, llm=llm)
    general_chat_node_partial = partial(general_chat_node, llm=llm)

    planner_llm = ChatPromptTemplate.from_messages([
        ("system", PLANNER_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ]) | llm.bind_tools(all_tools)

    reflection_llm = ChatPromptTemplate.from_messages([
        ("system", REFLECTION_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ]) | llm

    plan_node_partial = partial(plan_node, planner_llm=planner_llm)
    reflection_node_partial = partial(reflection_node, reflection_llm=reflection_llm)
    generate_answer_node_partial = partial(generate_answer_node, llm=llm)
    tool_node = ToolNode(all_tools)

    # Define the graph
    workflow = StateGraph(AgentState)

    workflow.add_node("router", intent_node_partial)
    workflow.add_node("human_trigger", human_trigger_node)
    workflow.add_node("general_chat", general_chat_node_partial)
    workflow.add_node("planner", plan_node_partial)
    workflow.add_node("tools", tool_node)
    workflow.add_node("reflector", reflection_node_partial)
    workflow.add_node("generator", generate_answer_node_partial)

    # Define the edges
    workflow.set_entry_point("router")

    def route_on_intent(state: AgentState):
        intent = state.get("intent", "query")
        logger.info(f"Routing based on intent: {intent}")
        if intent == "talk_human":
            return "human_trigger_path"
        elif intent == "general_chat":
            return "chat_path"
        else:  # "query" + any fallback
            return "planner_path"

    workflow.add_conditional_edges(
        "router", route_on_intent, {
            "planner_path": "planner",
            "human_trigger_path": "human_trigger",
            "chat_path": "general_chat",
        }
    )
    
    # Human Trigger goes to tools (to execute the handoff tool)
    workflow.add_edge("human_trigger", "tools")
    
    # Planner can either call tools or go directly to generator
    workflow.add_conditional_edges(
        "planner",
        should_continue,
        {
            "tools": "tools",
            "generate_answer": "generator"
        }
    )

    # Tools always go to the reflector
    workflow.add_edge("tools", "reflector")

    # Reflector can either proceed to generator or loop back to planner
    workflow.add_conditional_edges(
        "reflector",
        should_generate_or_replan,
        {
            "generate_answer": "generator",
            "replan": "planner",
        }
    )

    # General chat goes directly to END
    workflow.add_edge("general_chat", END)

    # Generator is the final step
    workflow.add_edge("generator", END)

    # Compile the graph with the passed-in checkpointer
    runnable_agent = workflow.compile(checkpointer=checkpointer)

    model_name = getattr(llm, 'model', getattr(llm, 'model_name', 'unknown'))
    logger.success(f"LangGraph agent assembled with model: {model_name} and Postgres checkpointer.")
    
    return runnable_agent
