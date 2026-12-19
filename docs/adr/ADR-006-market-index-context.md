# ADR-006: Market index data as context only, from FRED, through the existing job pipeline

- Status: Accepted (2026-12-18)
- Context owner: product service (`backend-product-service/.../market`), MCP server (`getIndexLevel`), AI service prompts

## Context

Customers ask "how is the market doing?". The original assistant had tools for live stock prices, financial
statements and web search (yfinance, DuckDuckGo). They were removed: the data was unofficial, unlicensed for
redistribution, unrelated to the platform's funds, and untestable, because answers changed with every run and
nothing in the evaluation could check them. Since then the assistant has said it has no market data.

A narrower feature answers the common question with one daily figure that has an official source, a date, and
deterministic changes the evaluation can verify.

## Decision

1. **Source: FRED** (Federal Reserve Bank of St. Louis), series `SP500` and `NASDAQ100`. The API is free and
   versioned, and gives one official daily close per series. An index without such a source, for example the
   Russell 2000, is reported as **"no data"**, never estimated or taken from another index.
2. **Pipeline: the platform's existing job path.** A row in `scheduled_task` → task service (Quartz) → Kafka
   topic `TASK_TRIGGER_UPDATE_MARKET_INDEX` → product service → MySQL `market_index_history`. The product
   service also refreshes once at startup so a fresh install has data. FRED is never called while answering a
   customer, so a FRED outage only makes the data older, and the answer says how old.
3. **Numbers computed in code.** The product service computes the change since the previous close, over one month
   and year to date, picks each base date (the last close on or before it), and writes the sentence the assistant
   quotes, including "data as of <date>". This follows the totals decision: the model does no arithmetic.
4. **Context only.** The platform's funds are simulated. The assistant must not compare a fund with an index or
   say a fund tracks, beats or lags one. The tool result and the generator prompt both say so, and a predictive
   question ("will the S&P go up?") is answered by the advice guard.
5. **Optional.** Without `FRED_API_KEY` nothing is fetched and the indices show "no data". Everything else works.
6. **No index data in the repository.** S&P and Nasdaq data on FRED is copyrighted by the index providers.
   It is fetched at runtime with each user's own key and never committed.

## Consequences

- One new MCP tool (`getIndexLevel`), one table, one scheduled job, one public read-only endpoint
  (`GET /public/market/indices[/{code}]`). No new service and no new infrastructure.
- Evaluation: `evaluation/market_cases.csv`. Each answer must match the product service's numbers for that day
  exactly, which can be checked; the earlier live-price tools could not be tested this way.
- While wiring the job we found that the task API (`/api/tasks/**`) accepted unauthenticated requests on a
  published port, so anyone could schedule a job publishing to any Kafka topic, including the support handoff
  queue. It now requires the internal service token (security checks K1, K2).

## Alternatives considered

- **Bring back live quotes (yfinance or a paid API).** Unofficial or paid, real-time numbers the evaluation cannot
  pin down, and it encourages exactly the questions the assistant must not answer (timing, picks).
- **Call FRED from the AI service as a tool.** Simpler, but every chat turn would depend on an external API and
  its rate limits, the numbers could change between the answer and the screen, and the web client would need
  its own copy of the logic.
