"""Token usage per model call, for cost tracking.

Every Gemini call logs one line:
    LLM_USAGE model=<name> input=<n> output=<n> reasoning=<n> total=<n>
`reasoning` counts thinking tokens when the model uses them (they are billed as output).
"""
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from loguru import logger


def usage_of(message: Any) -> dict:
    um = getattr(message, "usage_metadata", None) or {}
    details = um.get("output_token_details") or {}
    return {"input": um.get("input_tokens", 0), "output": um.get("output_tokens", 0),
            "reasoning": details.get("reasoning", 0), "total": um.get("total_tokens", 0)}


class UsageLogger(BaseCallbackHandler):
    def on_llm_end(self, response, **kwargs: Any) -> None:
        for gens in response.generations:
            for gen in gens:
                msg = getattr(gen, "message", None)
                if msg is None:
                    continue
                u = usage_of(msg)
                model = (getattr(msg, "response_metadata", None) or {}).get("model_name", "?")
                logger.info(f"LLM_USAGE model={model} input={u['input']} output={u['output']} "
                            f"reasoning={u['reasoning']} total={u['total']}")


usage_logger = UsageLogger()
