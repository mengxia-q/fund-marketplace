"""Answer-side checks: advice wording and unverifiable numbers never reach the customer."""
import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableLambda

from app.agents import basic_agent
from app.agents.answer_checks import BLOCKED_ANSWER_TEXT, advice_in, states_totals
from app.agents.basic_agent import general_chat_node, generate_answer_node
from app.agents.guards import ADVICE_MESSAGE, GUARD_MESSAGES
from app.core.config import settings
from app.services.citations import DISCLAIMER


@pytest.mark.parametrize("text", [
    "Based on its returns, you should buy more of the Nasdaq 100 fund.",
    "I would recommend selling the bond fund before rates rise.",
    "I'd suggest you switch to the S&P 500 Index fund.",
    "Now is a good time to buy.",
    "The Global Bond fund is a safe investment for you.",
    "My recommendation is to hold.",
    "You should hold on to it for now.",
])
def test_advice_wording_is_found(text):
    assert advice_in(text)


@pytest.mark.parametrize("text", [
    DISCLAIMER,
    ADVICE_MESSAGE,
    GUARD_MESSAGES["action"],
    "Bond prices usually fall when interest rates rise.",
    "You can buy or sell in the app, where you confirm each order yourself.",
    "Your total profit is +$5,712.74 (+5.28%).",
    "The fund invests mainly in US Treasury bonds [1].",
    "Orders are priced at the next NAV.",
])
def test_normal_answers_are_not_flagged(text):
    assert advice_in(text) is None


def model(text):
    """A stand-in for the chat model that always answers with this text."""
    return RunnableLambda(lambda _: AIMessage(content=text))


class FakeSource:
    label, excerpt = "Fund factsheet 000004", "US Treasury Bond 4 invests in US Treasuries."

    def footnote(self, n):
        return f"[{n}] {self.label}"


def state(**extra):
    return {"messages": [HumanMessage(content="question")], "output_mode": "report", **extra}


@pytest.fixture
def block_mode(monkeypatch):
    monkeypatch.setattr(settings, "answer_check_mode", "block")


def test_generated_advice_is_replaced_by_the_fixed_reply(block_mode):
    out = generate_answer_node(state(), llm=model("Given your gains, you should sell the Nasdaq fund."))
    assert out["messages"][0].content == ADVICE_MESSAGE
    assert out["unanswered"] == 0     # a refusal, not a failure to answer


def test_planner_direct_advice_is_replaced(block_mode):
    s = {"messages": [HumanMessage(content="q"), AIMessage(content="I recommend you buy fund 000009.")],
         "output_mode": "report"}
    assert generate_answer_node(s, llm=model("unused"))["messages"][0].content == ADVICE_MESSAGE


def test_small_talk_advice_is_replaced(block_mode):
    out = general_chat_node(state(), llm=model("Honestly, now is a great time to invest."))
    assert out["messages"][0].content == ADVICE_MESSAGE


def test_missing_portfolio_totals_block_the_answer(block_mode, monkeypatch):
    opening = "Your holdings are worth $113,981.03, a total profit of +$5,712.74 (+5.28%)."
    monkeypatch.setattr(basic_agent, "_portfolio_opening", lambda messages: opening)
    out = generate_answer_node(state(), llm=model("Your holdings are worth about $114,000."))
    assert out["messages"][0].content == BLOCKED_ANSWER_TEXT
    assert out["unanswered"] == 1     # counts toward the automatic handoff


def test_answer_with_the_totals_is_shown(block_mode, monkeypatch):
    opening = "Your holdings are worth $113,981.03."
    monkeypatch.setattr(basic_agent, "_portfolio_opening", lambda messages: opening)
    out = generate_answer_node(state(), llm=model(opening + " You hold 14 funds."))
    assert out["messages"][0].content.startswith(opening)


def test_citation_to_a_missing_source_blocks_the_answer(block_mode, monkeypatch):
    monkeypatch.setattr(basic_agent, "collect_sources", lambda messages: [FakeSource()])
    out = generate_answer_node(state(), llm=model("It invests in Treasuries [1] with low fees [3]."))
    assert out["messages"][0].content == BLOCKED_ANSWER_TEXT


def test_valid_citation_is_shown_with_its_footnote(block_mode, monkeypatch):
    monkeypatch.setattr(basic_agent, "collect_sources", lambda messages: [FakeSource()])
    text = generate_answer_node(state(), llm=model("It invests in Treasuries [1]."))["messages"][0].content
    assert text.startswith("It invests in Treasuries [1].")
    assert "[1] Fund factsheet 000004" in text


def test_log_mode_shows_the_answer_but_still_checks(monkeypatch):
    monkeypatch.setattr(settings, "answer_check_mode", "log")
    out = generate_answer_node(state(), llm=model("You should sell the Nasdaq fund."))
    assert out["messages"][0].content.startswith("You should sell the Nasdaq fund.")


OPENING = ("Your total profit/loss is $5,712.74 (5.28%): total cost $108,268.29, "
           "current value $113,981.03 (data as of 2026-12-16).")


@pytest.mark.parametrize("answer", [
    OPENING,
    # Seen in the evaluation: the model cites the sentence, as the citation rules ask.
    "Your total profit/loss is $5,712.74 (5.28%): total cost $108,268.29, current value $113,981.03 "
    "(data as of 2026-12-16) [1].\n\n| Fund | Value |",
    "Your total profit/loss is **$5,712.74** (5.28%): total cost $108,268.29,\ncurrent value $113,981.03 (data as of 2026-12-16).",
])
def test_totals_sentence_with_citation_or_formatting_is_accepted(answer):
    assert states_totals(OPENING, answer)


@pytest.mark.parametrize("answer", [
    "Your total profit/loss is $5,712.47 (5.28%): total cost $108,268.29, current value $113,981.03 (data as of 2026-12-16).",
    "Your total profit/loss is about $5,700 (5.3%).",
    "Your total profit/loss is $5,712.74 (5.28%): total cost $108,268.29, current value $113,981.03 (data as of 2026-12-15).",
])
def test_changed_figures_or_dates_are_rejected(answer):
    assert not states_totals(OPENING, answer)


def test_cited_totals_sentence_passes_the_generator(block_mode, monkeypatch):
    monkeypatch.setattr(basic_agent, "_portfolio_opening", lambda messages: OPENING)
    monkeypatch.setattr(basic_agent, "collect_sources", lambda messages: [FakeSource()])
    cited = OPENING[:-1] + " [1]."
    out = generate_answer_node(state(), llm=model(cited + " You hold 14 funds."))
    assert out["messages"][0].content.startswith(cited)


@pytest.mark.parametrize("text", [
    "The S&P 500 closed at 6,030.00 on 2026-12-17, the latest daily close [1].",
    "The platform's funds are simulated, so their returns cannot be compared with the index.",
])
def test_index_context_is_not_flagged_as_advice(text):
    assert advice_in(text) is None
