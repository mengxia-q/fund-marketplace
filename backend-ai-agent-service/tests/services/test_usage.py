from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, LLMResult

from app.core.usage import UsageLogger, usage_of


def test_usage_of_reads_tokens_and_thinking():
    msg = AIMessage(content="x", usage_metadata={"input_tokens": 1200, "output_tokens": 300, "total_tokens": 1500,
                                                 "output_token_details": {"reasoning": 120}})
    assert usage_of(msg) == {"input": 1200, "output": 300, "reasoning": 120, "total": 1500}


def test_logger_writes_one_line_per_call(mocker):
    info = mocker.patch("app.core.usage.logger.info")
    msg = AIMessage(content="x", usage_metadata={"input_tokens": 10, "output_tokens": 2, "total_tokens": 12},
                    response_metadata={"model_name": "gemini-x"})
    UsageLogger().on_llm_end(LLMResult(generations=[[ChatGeneration(message=msg)]]))
    assert info.call_args.args[0] == "LLM_USAGE model=gemini-x input=10 output=2 reasoning=0 total=12"
