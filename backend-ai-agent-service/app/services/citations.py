"""Citations for chat answers.

The model marks which source supports a statement with [1], [2], ...; the source list itself is
built here from this turn's tool results, so a title, page, date or link in a footnote always comes
from the platform or the document's metadata and never from the model. A marker that points to no
source is not given a footnote and is logged as a grounding warning.
"""
import re
from dataclasses import dataclass, field
from typing import Optional

from langchain_core.messages import HumanMessage, ToolMessage

DISCLAIMER = "This is not financial advice. Please consult a professional financial advisor."

CHUNK_SEPARATOR = "\n\n---\n\n"

# Header line of each retrieved passage, written by retrieve_from_reports.
_HEADER = re.compile(r"^Source: (?P<fields>.+)$", re.MULTILINE)

# A paragraph's own source line inside a compiled briefing, e.g.
# (Source: AMD, "AMD Reports Third Quarter 2026 Results", 2026-11-04, https://ir.amd.com/...)
_ORIGINAL = re.compile(r"\(Source: (?P<text>[^()]*?(?P<url>https?://[^\s()]+))\)")

_WRITTEN_DISCLAIMER = re.compile(r"not financial advice", re.IGNORECASE)

_MARKER = re.compile(r"\[(\d{1,2})\]")
_ROW_MARKER = re.compile(r"\|[ \t]*(?:\[\d{1,2}\][ \t]*)+$", re.MULTILINE)

_PLATFORM_LABELS = {
    "getUserAssets": "Your account holdings, platform data",
    "getFundDetail": "Fund details, platform data",
    "getFundList": "Fund list, platform data",
    "getIndexLevel": "Market index daily close, FRED (Federal Reserve Bank of St. Louis)",
    "get_user_profile": "Your profile, platform data",
    "recall_memories": "Your saved preferences",
}

_DATA_DATE = re.compile(r"(?:DATA AS OF|data as of):? (\d{4}-\d{2}-\d{2})")


@dataclass
class Source:
    label: str                       # what the footnote says
    excerpt: str = ""                # passage text shown to the model (documents only)
    originals: list = field(default_factory=list)   # original sources quoted inside the passage

    def footnote(self, n: int) -> str:
        line = f"[{n}] {self.label}"
        if self.originals:
            line += ". Original: " + "; ".join(self.originals)
        return line


def format_passage(metadata: dict, text: str) -> str:
    """One retrieved passage as the retrieval tool returns it: a header line, then the text."""
    page = metadata.get("page_label") or (metadata["page"] + 1 if isinstance(metadata.get("page"), int) else None)
    parts = [f"Source: {metadata.get('source', 'N/A')}"]
    if page is not None:
        parts.append(f"Page: {page}")
    for key, name in (("title", "Title"), ("fund_code", "Fund code"), ("as_of", "As of")):
        if metadata.get(key):
            parts.append(f"{name}: {metadata[key]}")
    parts.append(f"Audience: {metadata.get('audience', 'N/A')}")
    return " | ".join(parts) + "\n\n" + text


def _document_sources(output: str) -> list:
    sources = []
    for chunk in output.split(CHUNK_SEPARATOR):
        m = _HEADER.search(chunk)
        if not m:
            continue
        fields = dict(p.split(": ", 1) for p in ("Source: " + m["fields"]).split(" | ") if ": " in p)
        label = fields.get("Title") or fields.get("Source", "Document")
        details = []
        if fields.get("Title") and fields.get("Source"):
            details.append(fields["Source"])
        if fields.get("Page"):
            details.append(f"page {fields['Page']}")
        if fields.get("As of"):
            details.append(f"as of {fields['As of']}")
        if details:
            label += " (" + ", ".join(details) + ")"
        text = chunk[m.end():].strip()
        originals = list(dict.fromkeys(o["text"].strip() for o in _ORIGINAL.finditer(text)))
        sources.append(Source(label=label, excerpt=text, originals=originals))
    return sources


def _platform_source(tool_name: str, output: str) -> Optional[Source]:
    label = _PLATFORM_LABELS.get(tool_name)
    if not label:
        return None
    m = _DATA_DATE.search(output or "")
    return Source(label=f"{label}, as of {m.group(1)}" if m else label)


def collect_sources(messages: list) -> list:
    """The sources this turn's tools returned, in the order they were read, without duplicates."""
    turn = []
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            break
        if isinstance(msg, ToolMessage):
            turn.append(msg)
    sources, seen = [], set()
    for msg in reversed(turn):
        text = msg.content if isinstance(msg.content, str) else str(msg.content)
        if msg.name == "retrieve_from_reports":
            found = _document_sources(text)
        else:
            found = [s for s in [_platform_source(msg.name, text)] if s]
        for s in found:
            key = (s.label, s.excerpt[:200])
            if key not in seen:
                seen.add(key)
                sources.append(s)
    return sources


def sources_prompt(sources: list) -> str:
    """The numbered source list given to the model, so it can mark each statement."""
    lines = ["NUMBERED SOURCES for this answer. After each statement taken from a source, add its "
             "number in square brackets, for example [1] or [1][2]. Use only these numbers."]
    for n, s in enumerate(sources, 1):
        lines.append(f"[{n}] {s.label}" + (f"\nPassage: {s.excerpt}" if s.excerpt else ""))
    return "\n\n".join(lines)


def cited_numbers(answer: str) -> list:
    return [int(n) for n in _MARKER.findall(answer or "")]


UNKNOWN_CITATION = "answer cites sources that do not exist"


def finish_answer(answer: str, sources: list, disclaimer: bool = True) -> tuple:
    """The answer with its source footnotes and the disclaimer appended.

    Returns (text, warnings). Only sources the answer cites get a footnote. If the answer cites
    none although sources were read, every source read is listed, and a warning is returned."""
    warnings = []
    # A marker after a table row breaks the table: drop it (the table is cited in the text).
    answer = _ROW_MARKER.sub("|", answer)
    cited = cited_numbers(answer)
    valid = sorted({n for n in cited if 1 <= n <= len(sources)})
    unknown = sorted({n for n in cited if not 1 <= n <= len(sources)})
    if unknown:
        warnings.append(f"{UNKNOWN_CITATION}: {unknown}")
    text = answer.rstrip()
    if _WRITTEN_DISCLAIMER.search(text):
        disclaimer = False   # the model wrote it already; it has been streamed, so keep it
    if sources:
        if valid:
            notes = [sources[n - 1].footnote(n) for n in valid]
        else:
            warnings.append("answer cites no source although sources were read")
            notes = [s.footnote(n) for n, s in enumerate(sources, 1)]
        text += "\n\nSources:\n\n" + "\n\n".join(notes)
    if disclaimer:
        text += "\n\n" + DISCLAIMER
    return text, warnings
