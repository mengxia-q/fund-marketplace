"""Totals and data dates are computed in code, not by the model."""
import json

from app.services.tool_results import annotate, totals_sentence

HOLDINGS = [
    {"userId": 1, "fundCode": "000001", "totalCost": 11895.5, "currentValue": 10676.3547187,
     "updateTime": "2026-02-28T20:55:17"},
    {"userId": 1, "fundCode": "000003", "totalCost": 784.48, "currentValue": 678.19,
     "updateTime": "2026-02-27T10:00:00"},
]


def test_portfolio_totals_are_computed_exactly():
    out = annotate("getUserAssets", json.dumps(HOLDINGS))
    assert "holdings: 2" in out
    assert "total cost: $12,679.98" in out
    assert "current value: $11,354.54" in out
    assert "total profit/loss: -$1,325.44 (-10.45%)" in out
    assert "data as of: 2026-02-28" in out
    assert out.startswith(json.dumps(HOLDINGS))  # the original data is kept
    assert "| Fund | Shares | Value | Profit/Loss |" in out
    assert "| 000001 |  | $10,676.35 | -$1,219.15 (-10.25%) |" in out


def test_fund_detail_gets_its_data_date():
    fund = {"code": "000001", "netValue": 2.4755, "updateTime": "2026-02-28T20:55:17"}
    assert "DATA AS OF: 2026-02-28" in annotate("getFundDetail", json.dumps(fund))


def test_non_json_output_is_unchanged():
    assert annotate("getFundDetail", "Fund not found") == "Fund not found"


def test_records_without_dates_are_unchanged():
    raw = json.dumps([{"code": "000001"}])
    assert annotate("getFundList", raw) == raw


def test_daily_growth_rate_is_given_as_a_percentage():
    funds = [{"code": "000001", "dailyGrowthRate": -0.028, "updateTime": "2026-12-08T18:00:00"},
             {"code": "000003", "dailyGrowthRate": 0.0283, "updateTime": "2026-12-08T18:00:00"}]
    out = annotate("getFundList", json.dumps(funds))
    assert "000001: -2.80%; 000003: +2.83%" in out
    assert "DATA AS OF: 2026-12-08" in out


def test_totals_sentence_is_built_from_the_summary():
    out = annotate("getUserAssets", json.dumps(HOLDINGS))
    assert totals_sentence(out) == ("Your total profit/loss is -$1,325.44 (-10.45%): total cost $12,679.98, "
                                    "current value $11,354.54 (data as of 2026-02-28).")


def test_no_totals_sentence_without_a_summary():
    assert totals_sentence("[]") is None


def test_json_sent_as_a_json_string_is_annotated():
    out = annotate("getUserAssets", json.dumps(json.dumps(HOLDINGS)))
    assert "total profit/loss: -$1,325.44 (-10.45%)" in out
