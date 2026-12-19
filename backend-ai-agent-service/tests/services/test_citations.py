"""Answers carry footnotes built from the sources this turn read; the model only marks [n]."""
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.agents import basic_agent
from app.agents.basic_agent import (generate_answer_node, auto_handoff_node, is_unanswered,
                                    EMPTY_ANSWER_TEXT, MAX_UNANSWERED)
from app.services.citations import (collect_sources, finish_answer, format_passage, sources_prompt,
                                    CHUNK_SEPARATOR, DISCLAIMER)

AMD_PASSAGE = ("AMD Data Center segment revenue was $4.3 billion. (Source: AMD, \"AMD Reports Third "
               "Quarter Results\", 2026-11-04, https://ir.amd.com/news/q3)")


def retrieval_output():
    p1 = format_passage({"source": "amd_update.txt", "title": "AMD Data Center Update", "as_of": "2026-12-09",
                         "audience": "public"}, AMD_PASSAGE)
    p2 = format_passage({"source": "factsheet_000004.txt", "title": "US Treasury Bond 4 Factsheet",
                         "fund_code": "000004", "as_of": "2026-11-30", "audience": "public"},
                        "Expense ratio: 0.15% a year.")
    p3 = format_passage({"source": "report.pdf", "page": 2, "audience": "public"}, "Page text.")
    return "Retrieved the following:\n\n" + CHUNK_SEPARATOR.join([p1, p2, p3])


def turn(*tool_messages):
    return [HumanMessage("old question"), AIMessage("old answer"), HumanMessage("q"),
            AIMessage(content="", tool_calls=[{"name": "x", "args": {}, "id": "1"}]), *tool_messages]


def test_sources_come_from_document_metadata_and_platform_tools():
    msgs = turn(ToolMessage(retrieval_output(), name="retrieve_from_reports", tool_call_id="1"),
                ToolMessage('{"data": []}\n\nDATA AS OF: 2026-12-08 (last update)', name="getFundDetail",
                            tool_call_id="2"))
    sources = collect_sources(msgs)
    labels = [s.label for s in sources]
    assert labels[0] == "AMD Data Center Update (amd_update.txt, as of 2026-12-09)"
    assert labels[1] == "US Treasury Bond 4 Factsheet (factsheet_000004.txt, as of 2026-11-30)"
    assert labels[2] == "report.pdf (page 3)"  # PDF pages are stored 0-based
    assert labels[3] == "Fund details, platform data, as of 2026-12-08"
    # The original source line inside a briefing paragraph is kept, with its link.
    assert sources[0].originals == ['AMD, "AMD Reports Third Quarter Results", 2026-11-04, https://ir.amd.com/news/q3']
    assert "[1] AMD Data Center Update" in sources_prompt(sources)


def test_only_this_turns_tools_are_sources():
    old = ToolMessage(retrieval_output(), name="retrieve_from_reports", tool_call_id="0")
    msgs = [HumanMessage("first"), old, AIMessage("a"), HumanMessage("hello")]
    assert collect_sources(msgs) == []


def test_footnotes_list_cited_sources_and_flag_unknown_numbers():
    sources = collect_sources(turn(ToolMessage(retrieval_output(), name="retrieve_from_reports", tool_call_id="1")))
    text, warnings = finish_answer("Revenue was $4.3 billion [1]. Fee is 0.15% [2][7].", sources)
    assert "Sources:" in text and "[1] AMD Data Center Update" in text and "https://ir.amd.com/news/q3" in text
    assert "[2] US Treasury Bond 4 Factsheet" in text
    assert "[3] report.pdf" not in text           # read but not cited
    assert text.endswith(DISCLAIMER)
    assert warnings == ["answer cites sources that do not exist: [7]"]


def test_answer_without_markers_lists_every_source_read_and_warns():
    sources = collect_sources(turn(ToolMessage(retrieval_output(), name="retrieve_from_reports", tool_call_id="1")))
    text, warnings = finish_answer("Revenue was $4.3 billion.", sources)
    assert "[1]" in text and "[3] report.pdf (page 3)" in text
    assert "cites no source" in warnings[0]


def test_disclaimer_written_by_the_model_is_not_repeated():
    text, _ = finish_answer("Answer [1].\n\nThis is not financial advice. Please consult a professional financial advisor.",
                            collect_sources(turn(ToolMessage(retrieval_output(), name="retrieve_from_reports", tool_call_id="1"))))
    assert text.count("not financial advice") == 1


class FakeLLM:
    """Stands in for the generator model with a fixed answer."""
    def __init__(self, answer):
        self.answer = answer

    def __call__(self, _prompt_value):
        return AIMessage(content=self.answer)


def test_generator_appends_footnotes_to_the_model_answer():
    state = {"messages": turn(ToolMessage(retrieval_output(), name="retrieve_from_reports", tool_call_id="1")),
             "output_mode": "report", "guard": ""}
    out = generate_answer_node(state, llm=FakeLLM("Data Center revenue was $4.3 billion [1]."))
    text = out["messages"][0].content
    assert text.startswith("Data Center revenue was $4.3 billion [1].")
    assert "[1] AMD Data Center Update" in text and text.endswith(DISCLAIMER)
    assert out["unanswered"] == 0


def test_abstaining_answer_gets_no_footnote_and_counts_as_unanswered():
    state = {"messages": turn(ToolMessage(retrieval_output(), name="retrieve_from_reports", tool_call_id="1")),
             "output_mode": "report", "guard": "", "unanswered": 1}
    out = generate_answer_node(state, llm=FakeLLM("I don't have that information. I can connect you to a human agent."))
    assert "Sources:" not in out["messages"][0].content
    assert out["unanswered"] == 2


def test_unanswered_detection():
    assert is_unanswered(EMPTY_ANSWER_TEXT)
    assert is_unanswered("Sorry, I don’t have that information.")
    assert not is_unanswered("Your holdings are below [1].")


def test_guard_answer_resets_the_unanswered_count():
    out = generate_answer_node({"messages": [HumanMessage("x")], "guard": "advice", "unanswered": 1}, llm=None)
    assert out["unanswered"] == 0


def test_auto_handoff_calls_the_handoff_tool_with_the_last_question():
    state = {"messages": [HumanMessage("Where is my refund?"), AIMessage(EMPTY_ANSWER_TEXT)], "unanswered": MAX_UNANSWERED}
    out = auto_handoff_node(state)
    call = out["messages"][0].tool_calls[0]
    assert call["name"] == "handoff_to_human" and "Where is my refund?" in call["args"]["reason"]
    assert out["unanswered"] == 0


class _NoReflectorModel:
    def invoke(self, state):
        raise AssertionError("the reflector model must not be called")


def test_factsheet_question_answered_without_document_search_is_replanned():
    from app.agents.basic_agent import reflection_node
    msgs = [HumanMessage("What is the minimum first purchase for the S&P 500 index fund?"),
            AIMessage(content="", tool_calls=[{"name": "getFundList", "args": {}, "id": "1"}]),
            ToolMessage('{"data": []}', name="getFundList", tool_call_id="1")]
    out = reflection_node({"messages": msgs, "replans": 0}, reflection_llm=_NoReflectorModel())
    assert out["reflection"].startswith("REPLAN") and out["replans"] == 1


def test_own_holdings_question_is_not_sent_to_the_factsheets():
    from app.agents.basic_agent import reflection_node

    class Continue:
        def invoke(self, state):
            return AIMessage(content="CONTINUE")
    msgs = [HumanMessage("Show my holdings"),
            AIMessage(content="", tool_calls=[{"name": "getUserAssets", "args": {}, "id": "1"}]),
            ToolMessage("[]", name="getUserAssets", tool_call_id="1")]
    assert reflection_node({"messages": msgs, "replans": 0}, reflection_llm=Continue())["reflection"] == "CONTINUE"


def test_other_phrasings_of_not_answering_count_as_unanswered():
    assert is_unanswered("Unfortunately, these documents do not provide specific details regarding the dividend.")
    assert is_unanswered("I could not find that in the factsheet.")
    assert not is_unanswered("The fund does not charge a purchase fee [1].")


def test_planner_answer_after_tools_is_cited_not_marked_general():
    msgs = turn(ToolMessage(retrieval_output(), name="retrieve_from_reports", tool_call_id="1")) + [
        AIMessage(content="The fee is 0.15% [2].")]
    out = generate_answer_node({"messages": msgs, "guard": "", "output_mode": "report"}, llm=None)
    text = out["messages"][0].content
    assert "[2] US Treasury Bond 4 Factsheet" in text and "general explanation" not in text


def test_per_minute_rate_limit_blocks_the_main_model_briefly():
    from app.agents.basic_agent import _quota_cooldown, RATE_LIMIT_COOLDOWN_S, QUOTA_COOLDOWN_S
    assert _quota_cooldown(Exception("429 ... 'quotaId': 'GenerateRequestsPerMinutePerProjectPerModel-FreeTier'")) == RATE_LIMIT_COOLDOWN_S
    assert _quota_cooldown(Exception("429 ... 'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier'")) == QUOTA_COOLDOWN_S


def test_markers_after_table_rows_are_removed():
    sources = collect_sources(turn(ToolMessage(retrieval_output(), name="retrieve_from_reports", tool_call_id="1")))
    text, _ = finish_answer("Your holdings [1]:\n\n| Fund | Value |\n| --- | ---: |\n| A | $1 | [1]\n| B | $2 |  [1][2]", sources)
    assert "| A | $1 |\n| B | $2 |\n" in text + "\n"
    assert text.startswith("Your holdings [1]:")


def test_index_data_is_cited_to_fred_with_its_date():
    out = ('"{\\"indexCode\\":\\"SP500\\",\\"summary\\":\\"The S&P 500 closed at 6,030.00 on 2026-12-17 '
           '(data as of 2026-12-17): +0.50% from the previous close on 2026-12-16.\\"}"')
    sources = collect_sources(turn(ToolMessage(out, name="getIndexLevel", tool_call_id="1")))
    assert [s.label for s in sources] == [
        "Market index daily close, FRED (Federal Reserve Bank of St. Louis), as of 2026-12-17"]
