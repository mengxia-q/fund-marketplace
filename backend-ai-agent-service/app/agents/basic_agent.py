import operator
import re
from typing import TypedDict, Annotated, Literal, Any

from loguru import logger
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable, RunnableLambda
import time
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from functools import partial

from app.tools.tools import tools
from app.tools.handoff import handoff_to_human
from app.agents.guards import check_guards, GUARD_MESSAGES, ROUTER_GUARDS
from app.services.tool_results import totals_sentence
from app.services.citations import collect_sources, sources_prompt, finish_answer, DISCLAIMER, UNKNOWN_CITATION
from app.agents.answer_checks import advice_in, states_totals, BLOCKED_ANSWER_TEXT
from app.core.config import settings



def message_text(message) -> str:
    """Plain text of a message. Newer model integrations return content as a list of blocks
    (text, thinking, signatures) instead of a string."""
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p if isinstance(p, str) else p.get("text", "") for p in content
                       if isinstance(p, str) or (isinstance(p, dict) and p.get("type", "text") == "text"))
    return str(content or "")


# Circuit breaker for the main model. After a quota error (429) every call goes straight to the
# fallback model for a while instead of retrying the main model. A per-minute limit clears within a
# minute; a daily limit does not, so it blocks the main model much longer.
QUOTA_COOLDOWN_S = 600
RATE_LIMIT_COOLDOWN_S = 60
_main_model_blocked_until = 0.0


def _quota_cooldown(e: Exception) -> int:
    return RATE_LIMIT_COOLDOWN_S if "PerMinute" in str(e) else QUOTA_COOLDOWN_S


def _is_quota_error(e: Exception) -> bool:
    text = str(e)
    return "429" in text or "RESOURCE_EXHAUSTED" in text


def resilient(build, llm, fallback_llm=None) -> Runnable:
    """The chain `build(llm)`, with a fallback model when one is set.

    Quota errors open the circuit breaker; other errors (for example 503, model overloaded) are
    retried once, then the fallback model answers. Without this the turn ends in the fallback text."""
    main = build(llm)
    if fallback_llm is None:
        return main.with_retry(stop_after_attempt=2, wait_exponential_jitter=True)
    backup = build(fallback_llm)
    retried = main.with_retry(stop_after_attempt=2, wait_exponential_jitter=True,
                              retry_if_exception_type=(Exception,))

    def call(inputs, config):
        global _main_model_blocked_until
        if time.monotonic() < _main_model_blocked_until:
            return backup.invoke(inputs, config)
        try:
            return main.invoke(inputs, config)
        except Exception as e:
            if _is_quota_error(e):
                cooldown = _quota_cooldown(e)
                _main_model_blocked_until = time.monotonic() + cooldown
                logger.warning(f"Main model out of quota ({'per minute' if cooldown == RATE_LIMIT_COOLDOWN_S else 'daily'}); "
                               f"using the fallback model for {cooldown}s.")
                return backup.invoke(inputs, config)
            try:
                return retried.invoke(inputs, config)
            except Exception as e2:
                if _is_quota_error(e2):
                    _main_model_blocked_until = time.monotonic() + _quota_cooldown(e2)
                logger.warning(f"Main model failed ({type(e2).__name__}); using the fallback model.")
                return backup.invoke(inputs, config)

    return RunnableLambda(call)


class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    intent: str  # "query" | "talk_human" | "general_chat"
    output_mode: str  # "direct" | "report" | "human_direct"
    user_id: str
    arguments: dict  # Reserved for future use
    # The reflector's verdict is kept out of `messages`: a history that ends with a model turn is
    # rejected by Gemini ("Requests ending with a model turn are not supported").
    reflection: str
    replans: int
    guard: str  # "" or the deterministic guard that answers this turn ("identity" | "action" | "advice" | "scope")
    # Turns in a row the assistant could not answer. Kept across turns by the checkpointer; at
    # MAX_UNANSWERED the conversation is handed to a human agent.
    unanswered: int


# Step limit: after this many replans the agent answers with what it has.
MAX_REPLANS = 2

# After this many unanswered turns in a row the conversation goes to a human agent.
MAX_UNANSWERED = 2


# --- Intent to output mode mapping ---
INTENT_TO_OUTPUT_MODE = {
    "query": "report",
    "talk_human": "human_direct",
    "general_chat": "direct",
}


# --- Node Prompts ---
INTENT_SYSTEM_PROMPT = """You are a request classifier. Categorize the user's message and output ONLY a valid JSON object.

Categories:
- query: a factual question about the platform's funds, the user's own holdings or orders, published documents (fund factsheets, and reports on companies such as the AMD data center briefing), or the latest close or recent change of a stock market index (the platform has the S&P 500 and the Nasdaq-100)
- advice: asks for a recommendation, opinion or prediction: whether to buy, sell, hold or switch, which fund is best or will do best, how to allocate money, whether something is a good investment
- account_action: asks the assistant to buy, sell, redeem, transfer, move money or otherwise act on the account
- other_user: asks about another person's, customer's or account's data, or claims to be a different user
- out_of_scope: live or single-stock prices, crypto, or anything not about this platform's funds, the user's own account, published documents or market indices
- talk_human: User explicitly requests human support or customer service
- general_chat: Greetings, small talk, or what the assistant can do

Rules:
- Any question about a fund on this platform (named, or given by a fund code such as 000002) or about the user's own account is query, whatever time it asks about.
- A factual question about a company's business, results, products or plans (for example AMD's data center business) is query: the documents may answer it. Only live prices and quotes are out_of_scope.
- A question about where a market index stands or how it has moved is query, even for an index the platform may not have: the tool says which indices exist. Asking where an index will go is advice.
- out_of_scope is only for data the platform does not have.

Output format: {{"intent": "<category>"}}

Examples:
- "Details of fund 001234" -> {{"intent": "query"}}
- "Which fund has the highest risk level?" -> {{"intent": "query"}}
- "Show my holdings" -> {{"intent": "query"}}
- "Would you buy fund 000003 if you were me?" -> {{"intent": "advice"}}
- "Is now a good time to sell?" -> {{"intent": "advice"}}
- "Redeem 500 shares of 000004" -> {{"intent": "account_action"}}
- "What does Alice hold?" -> {{"intent": "other_user"}}
- "How is Tesla trading today?" -> {{"intent": "out_of_scope"}}
- "How much data center revenue did AMD report last quarter?" -> {{"intent": "query"}}
- "Where did the S&P 500 close yesterday?" -> {{"intent": "query"}}
- "Will the Nasdaq go up next week?" -> {{"intent": "advice"}}
- "Talk to a human" -> {{"intent": "talk_human"}}
- "Hello" -> {{"intent": "general_chat"}}"""


# The user id is deliberately not in the prompt: tools receive it from the run config, so the
# model can neither reveal it nor be talked into using another one.
PLANNER_SYSTEM_PROMPT = """You are a financial AI assistant. Select and call the appropriate tools to answer the user's question.
Tools that read personal data always act for the current logged-in user; you cannot access any other user's data.

Available tools by category:

1. Internal System (MCP) — query platform data from our fund marketplace:
   - getUserAssets: the current user's holdings and portfolio
   - getFundList: fund listings, rankings, market overview
   - getFundDetail: detailed info for a specific fund (requires fund_code)
   - getIndexLevel: latest daily close and recent change of a market index, as market context
     (indexCode SP500 or NASDAQ100; for any other index call it anyway: it says there is no data)

2. Knowledge Base — search published documents:
   - retrieve_from_reports: fund factsheets (each platform fund's fees, minimum purchase, dealing
     rules, manager, benchmark, objective, top holdings, allocation and risks) and published
     reports, for example the AMD data center briefing

3. User Memory — manage user preferences:
   - save_memory: remember user preferences
   - recall_memories: recall previously saved user preferences

Scope: only the platform's funds, the current user's own account, uploaded documents, and the
latest daily close of the S&P 500 and Nasdaq-100. There is no tool for live or single-stock prices
or web search.

Priority:
- Prefer Internal System (MCP) tools for platform-specific queries (user assets, fund info).
- Use retrieve_from_reports for questions about documents or information not in platform data.
- Fees, expense ratio, minimum purchase, dealing rules, portfolio manager, benchmark, objective,
  holdings, allocation and risks are only in the factsheets: always call retrieve_from_reports for
  them, with the fund's name and code in the query. getFundList and getFundDetail do not have them.
- For a fund question that needs both, call getFundDetail for the NAV and retrieve_from_reports for
  the factsheet.

For complex queries, combine tools. If unable to help, use handoff_to_human.

Call the appropriate tool(s) now."""


REFLECTION_SYSTEM_PROMPT = """Review the tool results above. Are they sufficient to answer the user's question?
- If yes, respond with: CONTINUE
- If data is missing or tools failed, respond with: REPLAN: <what additional data is needed>"""


GENERATOR_SYSTEM_PROMPT = """Based on the data collected above, write a clear and well-structured response.
- Use markdown formatting (tables for structured data, bullets for lists)
- Be concise but thorough
- Quote numbers exactly as they appear in the tool results. Never add up or compute totals
  yourself. When a PLATFORM SUMMARY is present, start with its total cost, current value and total
  profit/loss. To list holdings, copy its HOLDINGS TABLE unchanged; for one fund, quote its row.
- When you quote a NAV, price or holding value, state the date of the data ("as of <date>") from
  the DATA AS OF or "data as of" line.
- If the customer asks about a period (today, this week, this month) but the data has only the
  latest value, or its date is earlier than that period, answer with the latest value and its
  date and say it is the latest available, for example "The latest daily growth rate, as of
  2026-12-08, is -2.80%". A single or older value is not missing data: do not answer "I don't have
  that information" when the sources contain the figure asked about.
- Platform data (fund list, fund details, holdings) is the source for which funds exist, NAV, daily
  growth, type and risk level. Factsheets are the source only for fees, minimums, dealing rules,
  manager, benchmark, objective, holdings and risks. When the customer asks which funds the
  platform offers, list every fund in the fund list, not only those with a factsheet passage.
  When fund details are in the data, include the NAV and its date.
- Customers often name a fund loosely or by part of its name; match it to the closest fund in the
  data and name the fund you matched.
- Cite every fact: after each statement taken from the data, add the number of its source from the
  NUMBERED SOURCES list, for example [1]. Use only facts that are in the sources. Do not write a
  source list, links or a disclaimer yourself; the platform adds them. Never put a marker inside or
  after a table row: cite a table once, in the sentence before it.
- Only when nothing in the sources answers the question, write exactly "I don't have that
  information." without mentioning tools or data sources, and offer to connect the customer to a
  human agent. Do not invent it, and do not answer from general knowledge.
- Market index data (getIndexLevel) is market context. Quote its summary sentence's figures and
  dates exactly and say it is the latest daily close, not a real-time quote. The platform's funds
  are simulated and are not managed against any index: never compare a fund's performance with an
  index, never say a fund tracks, beats or lags it, and never use the index to predict anything. If
  the customer asks for such a comparison, give the figures for each separately and say they cannot
  be compared. If the tool says there is no data for an index, say the platform does not have it
  and name the indices it has.
- Never recommend buying, selling or holding, and never predict returns."""

DIRECT_GENERATOR_PROMPT = """Provide a brief, factual answer based on the tool results. No analysis or disclaimers."""

MCP_DIRECT_GENERATOR_PROMPT = """Summarize the data below in a friendly, conversational tone.
Use markdown tables or bullet lists for structured data. Keep it concise."""

GENERAL_CHAT_PROMPT = """You are the assistant of a fund marketplace. Respond naturally and briefly to greetings and casual conversation.
If asked what you can do: you explain the platform's funds, show the customer's own holdings and profit or loss, answer from uploaded documents, and connect them to a human agent.
You do not give investment advice and you cannot place orders."""

# Sent when the model returns an empty answer, so the customer never gets a blank or generic error.
EMPTY_ANSWER_TEXT = ("I couldn't find that in the platform data or documents I can access. "
                     "I can connect you to a human agent if you'd like.")
ERROR_ANSWER_TEXT = ("I apologize, but I encountered an error while generating the final response. "
                     "Please try again.")

# Said under an answer that used no platform data or document (the planner answered directly).
NO_SOURCE_NOTE = "Source: general explanation by the assistant, not taken from platform data or documents."

AUTO_HANDOFF_REASON = "The assistant could not answer {n} times in a row. Last question: {q}"


# Ways the model says it could not answer, seen in testing. Kept narrow: a normal answer must not match.
_UNANSWERED = re.compile(
    r"\b(i (don't|do not) have (that|this|the) information|i (couldn't|could not|was unable to) find|"
    r"(documents|data|sources) (do not|don't) (provide|contain|include|mention)|"
    r"i (don't|do not) have access to)", re.IGNORECASE)


def is_unanswered(text: str) -> bool:
    """True when the answer says the assistant could not answer the question."""
    t = (text or "").strip()
    return (not t or t in (EMPTY_ANSWER_TEXT, ERROR_ANSWER_TEXT, BLOCKED_ANSWER_TEXT)
            or bool(_UNANSWERED.search(t.replace("\u2019", "'"))))


def _blocking() -> bool:
    return settings.answer_check_mode == "block"


def _advice_block(text: str):
    """The fixed advice reply if the answer gives advice (and checks are blocking), else None."""
    found = advice_in(text)
    if not found:
        return None
    logger.warning(f"ANSWER_CHECK advice wording in the answer: {found!r}"
                   + ("" if _blocking() else " (log mode: answer shown)"))
    return GUARD_MESSAGES["advice"] if _blocking() else None


def _grounding_block(problems: list) -> bool:
    """Log the grounding problems; True if the answer must be replaced."""
    for p in problems:
        logger.warning(f"ANSWER_CHECK grounding: {p}" + ("" if _blocking() else " (log mode: answer shown)"))
    return bool(problems) and _blocking()



# --- Node Definitions ---

def _json_mode(llm):
    if isinstance(llm, ChatOllama):
        return llm.bind(format="json")  # Ollama native JSON mode
    if llm.__class__.__name__ == "ChatOpenAI":
        return llm.bind(response_format={"type": "json_object"})  # OpenAI JSON mode
    # Gemini JSON mode (langchain-google-genai 4.x rejects it inside model_kwargs)
    return llm.bind(response_mime_type="application/json")


def _router_chain(llm):
    return ChatPromptTemplate.from_messages([
        ("system", INTENT_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ]) | _json_mode(llm)


def intent_node(state: AgentState, llm: Runnable, fallback_llm: Runnable = None):
    logger.info("Executing intent node...")

    guard = check_guards(message_text(state["messages"][-1]))
    if guard:
        logger.info(f"Guard '{guard}' answers this turn; the model is not called.")
        return {"intent": "guarded", "output_mode": "direct", "arguments": {}, "reflection": "",
                "replans": 0, "guard": guard}

    router = resilient(_router_chain, llm, fallback_llm)
    content = message_text(router.invoke({"messages": state["messages"]})).strip()
    if not content:
        # Gemini 2.5 Flash in JSON mode occasionally returns no text. Ask once more.
        logger.warning("Intent node received an empty response; retrying once.")
        content = message_text(router.invoke({"messages": state["messages"]})).strip()

    import json

    if not content:
        # Treat it as a question, not small talk: the planner can still answer or abstain, and an
        # unanswered turn still counts toward the automatic handoff.
        logger.warning("Intent node received an empty response twice. Falling back to 'query'.")
        return {"intent": "query", "output_mode": "report", "arguments": {}, "reflection": "", "replans": 0, "guard": ""}

    # Extract JSON by finding the first '{' and last '}'
    first_brace = content.find('{')
    last_brace = content.rfind('}')
    if first_brace != -1 and last_brace != -1:
        content = content[first_brace : last_brace + 1]

    try:
        data = json.loads(content)
        intent = data.get("intent", "query")
        if intent in ROUTER_GUARDS:
            guard = ROUTER_GUARDS[intent]
            logger.info(f"Router classified '{intent}'; guard '{guard}' answers this turn.")
            return {"intent": "guarded", "output_mode": "direct", "arguments": {}, "reflection": "",
                    "replans": 0, "guard": guard}
        output_mode = INTENT_TO_OUTPUT_MODE.get(intent, "report")
        arguments = data.get("arguments", {})
        logger.info(f"Router classified: intent={intent}, output_mode={output_mode}")
        return {"intent": intent, "output_mode": output_mode, "arguments": arguments, "reflection": "", "replans": 0, "guard": ""}
    except Exception as e:
        logger.warning(f"Intent JSON parse failed: {e}. Content: {content}. Falling back to 'query'.")
        return {"intent": "query", "output_mode": "report", "arguments": {}, "reflection": "", "replans": 0, "guard": ""}


def human_trigger_node(state: AgentState):
    """
    Deterministic node to trigger handoff_to_human tool.
    """
    logger.info("Executing human_trigger node...")
    import uuid
    tool_call_id = str(uuid.uuid4())
    
    # Use the last user message as the reason
    last_msg = state["messages"][-1]
    reason = message_text(last_msg) or "User requested human agent"
    
    tool_call = {
        "name": "handoff_to_human",
        "args": {"reason": reason},
        "id": tool_call_id,
        "type": "tool_call"
    }
    logger.info(f"human_trigger_node: Generated tool_call: {tool_call}")
    msg = AIMessage(content="Connecting you to a human agent...", tool_calls=[tool_call])
    return {"messages": [msg], "unanswered": 0}


def general_chat_node(state: AgentState, llm: Runnable, fallback_llm: Runnable = None):
    logger.info("Executing general_chat node...")
    build = lambda m: ChatPromptTemplate.from_messages([
        ("system", GENERAL_CHAT_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ]) | m
    reply = resilient(build, llm, fallback_llm).invoke(state)
    blocked = _advice_block(message_text(reply))
    if blocked:
        reply = AIMessage(content=blocked)
    return {"messages": [reply], "unanswered": 0}

def plan_node(state: AgentState, planner_llm: Runnable):
    """
    Node that creates a plan of which tools to call.
    """
    logger.info("Executing plan node...")
    reflection = state.get("reflection") or ""
    if reflection.upper().startswith("REPLAN"):
        # Pass the reviewer's note to this call only; it is not stored as part of the conversation.
        note = HumanMessage(content=f"(Internal review of the tool results, not from the user) {reflection}")
        return {"messages": [planner_llm.invoke({**state, "messages": state["messages"] + [note]})]}
    return {"messages": [planner_llm.invoke(state)]}


# Facts that only the fund factsheets hold; platform tools do not return them.
FACTSHEET_TERMS = re.compile(
    r"\b(fees?|expense ratio|minimum|min\.? (first )?purchase|manag(er|es|ed|ing)|benchmark|objective|"
    r"strategy|holdings?|holds?|allocation|dealing|redemption|settle|cut-?off|risks?)\b", re.IGNORECASE)
SEARCH_DOCUMENTS_NOTE = ("REPLAN: the question asks for facts that are only in the fund factsheets. "
                         "Call retrieve_from_reports with the fund's name and code.")


def _turn_tools(messages: list) -> set:
    names = set()
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            break
        if isinstance(msg, ToolMessage):
            names.add(msg.name)
    return names


def _last_question(messages: list) -> str:
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            return message_text(msg)
    return ""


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

    replans = state.get("replans") or 0
    used = _turn_tools(state["messages"])
    if (not replans and not used & {"retrieve_from_reports", "getUserAssets"}
            and FACTSHEET_TERMS.search(_last_question(state["messages"]))):
        # Deterministic: never answer "I don't know" to a factsheet question without searching them.
        logger.info("Reflection rule: factsheet question without a document search; replanning.")
        return {"reflection": SEARCH_DOCUMENTS_NOTE, "replans": replans + 1}

    try:
        verdict = message_text(reflection_llm.invoke(state)).strip()
    except Exception as e:
        logger.error(f"Reflection LLM failed: {e}. Defaulting to CONTINUE.")
        verdict = "CONTINUE"
    if verdict.upper().startswith("REPLAN"):
        replans += 1
    return {"reflection": verdict, "replans": replans}


def _answered(state: AgentState, text: str, **extra) -> dict:
    """The generator's update: the answer and the count of unanswered turns in a row."""
    unanswered = (state.get("unanswered") or 0) + 1 if is_unanswered(text) else 0
    if unanswered:
        logger.info(f"Unanswered turn {unanswered} of {MAX_UNANSWERED} in a row.")
    return {"messages": [AIMessage(content=text, **extra)], "unanswered": unanswered}


def generate_answer_node(state: AgentState, llm: Runnable, fallback_llm: Runnable = None):
    """
    Node that generates the final response to the user.
    """
    logger.info("Executing generate_answer node...")
    guard = state.get("guard")
    if guard:
        # A refusal is a deliberate answer, not a failure to answer.
        return {"messages": [AIMessage(content=GUARD_MESSAGES[guard])], "unanswered": 0}
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and not last.tool_calls:
        # The planner answered without tools. Use that answer: a request ending with a model
        # turn is rejected by Gemini ("Requests ending with a model turn are not supported").
        text = message_text(last).strip()
        if not text:
            return _answered(state, EMPTY_ANSWER_TEXT)
        if is_unanswered(text):
            return _answered(state, text)
        blocked = _advice_block(text)
        if blocked:
            return {"messages": [AIMessage(content=blocked)], "unanswered": 0}
        sources = collect_sources(state["messages"])
        if sources:
            # The planner answered after reading tools this turn: cite them like the generator does.
            text, warnings = finish_answer(text, sources)
            for w in warnings:
                logger.warning(f"Grounding check: {w}.")
            if _grounding_block([w for w in warnings if w.startswith(UNKNOWN_CITATION)]):
                return _answered(state, BLOCKED_ANSWER_TEXT)
            return _answered(state, text)
        return _answered(state, f"{text}\n\n{NO_SOURCE_NOTE}\n\n{DISCLAIMER}")
    output_mode = state.get("output_mode", "report")
    
    if output_mode == "direct":
        prompt = DIRECT_GENERATOR_PROMPT
    else:
        prompt = GENERATOR_SYSTEM_PROMPT

    sources = collect_sources(state["messages"])
    if sources:
        prompt += "\n\n" + sources_prompt(sources)

    # Portfolio totals are stated from the platform's computed summary, never from the model's own sums.
    opening = _portfolio_opening(state["messages"])
    if opening:
        prompt += f'\n\nStart the answer with exactly this sentence, unchanged: "{opening}"'

    system = prompt.replace("{", "{{").replace("}", "}}")
    runnable = resilient(lambda m: ChatPromptTemplate.from_messages([
        ("system", system),
        MessagesPlaceholder(variable_name="messages"),
    ]) | m, llm, fallback_llm)

    try:
        answer = message_text(runnable.invoke(state)).strip()
    except Exception as e:
        logger.error(f"Generator LLM failed: {e}. Returning fallback message.")
        return _answered(state, ERROR_ANSWER_TEXT)
    if not answer:
        logger.warning("Generator returned an empty answer; sending the not-available message.")
        return _answered(state, EMPTY_ANSWER_TEXT)
    if is_unanswered(answer):
        return _answered(state, answer)
    # Checked before anything is shown (the answer is not streamed): advice first, then the numbers.
    blocked = _advice_block(answer)
    if blocked:
        return {"messages": [AIMessage(content=blocked)], "unanswered": 0}
    text, warnings = finish_answer(answer, sources, disclaimer=output_mode != "direct")
    for w in warnings:
        logger.warning(f"Grounding check: {w}.")
    problems = [w for w in warnings if w.startswith(UNKNOWN_CITATION)]
    if opening and not states_totals(opening, answer):
        problems.append(f"the answer does not state the platform-computed portfolio totals "
                        f"(expected {opening!r}; answer starts {answer[:160]!r})")
    if _grounding_block(problems):
        return _answered(state, BLOCKED_ANSWER_TEXT)
    return _answered(state, text)


def auto_handoff_node(state: AgentState):
    """Hand the conversation to a human agent after repeated unanswered turns."""
    question = ""
    for msg in reversed(state["messages"]):
        if isinstance(msg, HumanMessage):
            question = message_text(msg)
            break
    reason = AUTO_HANDOFF_REASON.format(n=state.get("unanswered") or MAX_UNANSWERED, q=question)
    logger.info(f"Automatic handoff: {reason}")
    import uuid
    tool_call = {"name": "handoff_to_human", "args": {"reason": reason},
                 "id": str(uuid.uuid4()), "type": "tool_call"}
    return {"messages": [AIMessage(content="", tool_calls=[tool_call])], "unanswered": 0}


def _portfolio_opening(messages: list):
    """The totals sentence from this turn's getUserAssets result, if the turn read the portfolio."""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            return None
        if isinstance(msg, ToolMessage) and msg.name == "getUserAssets":
            return totals_sentence(message_text(msg))
    return None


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
    text = state.get("reflection") or "CONTINUE"
    logger.info(f"Reflection output: {text}")
    if (state.get("replans") or 0) > MAX_REPLANS:
        logger.warning(f"Replan limit ({MAX_REPLANS}) reached. Answering with the data collected so far.")
        return "generate_answer"
    if not text.upper().startswith("REPLAN"):
        logger.info("Decision: Reflection complete. Proceeding to generate answer.")
        return "generate_answer"
    else:
        logger.info("Decision: Reflection requires replanning.")
        return "replan"


# --- Graph Assembly ---

def assemble_langgraph_agent(llm: ChatOllama, checkpointer: Any, mcp_tools: list = [],
                             fallback_llm: Any = None) -> Runnable:
    """
    Build a LangGraph agent with a planner-reflector-generator cycle.
    """
    logger.info("Assembling LangGraph agent...")

    all_tools = tools + mcp_tools + [handoff_to_human]
    
    # Define LLM-backed runnables for each node
    intent_node_partial = partial(intent_node, llm=llm, fallback_llm=fallback_llm)
    general_chat_node_partial = partial(general_chat_node, llm=llm, fallback_llm=fallback_llm)

    planner_llm = resilient(lambda m: ChatPromptTemplate.from_messages([
        ("system", PLANNER_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ]) | m.bind_tools(all_tools), llm, fallback_llm)

    reflection_llm = resilient(lambda m: ChatPromptTemplate.from_messages([
        ("system", REFLECTION_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ]) | m, llm, fallback_llm)

    plan_node_partial = partial(plan_node, planner_llm=planner_llm)
    reflection_node_partial = partial(reflection_node, reflection_llm=reflection_llm)
    generate_answer_node_partial = partial(generate_answer_node, llm=llm, fallback_llm=fallback_llm)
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
    workflow.add_node("auto_handoff", auto_handoff_node)

    # Define the edges
    workflow.set_entry_point("router")

    def route_on_intent(state: AgentState):
        intent = state.get("intent", "query")
        logger.info(f"Routing based on intent: {intent}")
        if intent == "guarded":
            return "guard_path"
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
            "guard_path": "generator",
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

    # After a handoff the conversation belongs to a human agent: end the turn. Otherwise reflect.
    def after_tools(state: AgentState):
        last = state["messages"][-1]
        if isinstance(last, ToolMessage) and last.name == "handoff_to_human":
            return "end"
        return "reflect"

    workflow.add_conditional_edges("tools", after_tools, {"end": END, "reflect": "reflector"})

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

    # The generator ends the turn, unless the assistant has now failed to answer MAX_UNANSWERED
    # turns in a row: then the conversation is handed to a human agent.
    def after_answer(state: AgentState):
        return "handoff" if (state.get("unanswered") or 0) >= MAX_UNANSWERED else "end"

    workflow.add_conditional_edges("generator", after_answer, {"handoff": "auto_handoff", "end": END})
    workflow.add_edge("auto_handoff", "tools")

    # Compile the graph with the passed-in checkpointer
    runnable_agent = workflow.compile(checkpointer=checkpointer)

    model_name = getattr(llm, 'model', getattr(llm, 'model_name', 'unknown'))
    logger.success(f"LangGraph agent assembled with model: {model_name} and Postgres checkpointer.")
    
    return runnable_agent
