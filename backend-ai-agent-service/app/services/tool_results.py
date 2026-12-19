"""Deterministic additions to platform tool results.

The model is not trusted with arithmetic or dates: in testing it summed a 14-fund portfolio and
reported a different, wrong total on each run, and quoted NAVs without their date. Totals are
computed here and the data date is taken from the records, so the model only has to quote them.
"""
import json
import re
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Optional

CENT = Decimal("0.01")


def _money(value: Decimal) -> str:
    q = value.quantize(CENT, rounding=ROUND_HALF_UP)
    sign = "-" if q < 0 else ""
    return f"{sign}${abs(q):,.2f}"


def _records(data: Any) -> Optional[list]:
    if isinstance(data, dict):
        data = data.get("data", data)
    if isinstance(data, dict):
        return [data]
    if isinstance(data, list) and all(isinstance(r, dict) for r in data):
        return data
    return None


def _data_date(records: list) -> Optional[str]:
    stamps = [str(r.get("updateTime") or r.get("createTime") or "") for r in records]
    stamps = [s for s in stamps if s]
    return max(stamps)[:10] if stamps else None


def portfolio_summary(records: list) -> Optional[str]:
    if not records or not all("totalCost" in r and "currentValue" in r for r in records):
        return None
    cost = sum(Decimal(str(r["totalCost"])) for r in records)
    value = sum(Decimal(str(r["currentValue"])) for r in records)
    pl = value - cost
    pct = (pl / cost * 100).quantize(CENT, rounding=ROUND_HALF_UP) if cost else Decimal(0)
    line = (f"PLATFORM SUMMARY (computed by the platform; quote these figures exactly and do not "
            f"recompute them): holdings: {len(records)}; total cost: {_money(cost)}; current value: "
            f"{_money(value)}; total profit/loss: {_money(pl)} ({pct}%)")
    date = _data_date(records)
    line = f"{line}; data as of: {date}." if date else f"{line}."
    table = "\n".join(["| Fund | Shares | Value | Profit/Loss |", "| --- | ---: | ---: | ---: |"]
                      + [_holding_row(r) for r in records])
    return f"{line}\nHOLDINGS TABLE (copy it unchanged when listing holdings):\n{table}"


def _holding_row(r: dict) -> str:
    name = r.get("fundName") or r.get("fundCode") or "fund"
    cost, value = Decimal(str(r["totalCost"])), Decimal(str(r["currentValue"]))
    pl = value - cost
    pct = (pl / cost * 100).quantize(CENT, rounding=ROUND_HALF_UP) if cost else Decimal(0)
    shares = r.get("totalShares")
    shares_txt = f"{Decimal(str(shares)).quantize(CENT, rounding=ROUND_HALF_UP):,}" if shares is not None else ""
    return f"| {name} | {shares_txt} | {_money(value)} | {_money(pl)} ({pct}%) |"


_SUMMARY = re.compile(
    r"total cost: (?P<cost>-?\$[\d,.]+); current value: (?P<value>-?\$[\d,.]+); "
    r"total profit/loss: (?P<pl>-?\$[\d,.]+) \((?P<pct>-?[\d.]+)%\)(?:; data as of: (?P<date>[\d-]+))?")


def totals_sentence(tool_output: str) -> Optional[str]:
    """The opening sentence an answer about this portfolio must start with, built from the summary."""
    m = _SUMMARY.search(tool_output or "")
    if not m:
        return None
    date = f" (data as of {m['date']})" if m["date"] else ""
    return (f"Your total profit/loss is {m['pl']} ({m['pct']}%): total cost {m['cost']}, "
            f"current value {m['value']}{date}.")


def annotate(tool_name: str, output: str) -> str:
    """Append computed totals and the data date to a platform tool's JSON result."""
    try:
        data = json.loads(output)
        if isinstance(data, str):  # the MCP server sends JSON encoded as a JSON string
            data = json.loads(data)
        records = _records(data)
    except (ValueError, TypeError):
        return output
    if not records:
        return output
    if tool_name == "getUserAssets":
        summary = portfolio_summary(records)
        if summary:
            return f"{output}\n\n{summary}"
    notes = []
    changes = daily_changes(records)
    if changes:
        notes.append(changes)
    date = _data_date(records)
    if date:
        notes.append(f"DATA AS OF: {date} (last update of these records). State this date when quoting values.")
    return "\n\n".join([output, *notes]) if notes else output


def daily_changes(records: list) -> Optional[str]:
    """dailyGrowthRate is a fraction (-0.028 is -2.80%); the model showed it as "-0.0280%"."""
    rows = [r for r in records if r.get("dailyGrowthRate") is not None and (r.get("code") or r.get("fundCode"))]
    if not rows:
        return None
    parts = []
    for r in rows:
        pct = (Decimal(str(r["dailyGrowthRate"])) * 100).quantize(CENT, rounding=ROUND_HALF_UP)
        parts.append(f"{r.get('code') or r.get('fundCode')}: {'+' if pct > 0 else ''}{pct}%")
    return ("DAILY CHANGE AS A PERCENTAGE (dailyGrowthRate is a fraction; quote these percentages, "
            "not the raw dailyGrowthRate): " + "; ".join(parts) + ".")
