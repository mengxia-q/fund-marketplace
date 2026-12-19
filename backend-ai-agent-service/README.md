# AI assistant service

FastAPI + LangGraph service behind the customer chat and the support console's agent assist. It answers
questions about the signed-in customer's own account and the platform's funds, from live platform data
(through an MCP server) and approved documents (RAG), with citations. It does not give advice, trade, or
reveal other customers' data.

![AI assistant](../docs/images/client-ai-assistant.png)

## Request flow

```mermaid
flowchart LR
    Q[Customer message] --> R{router<br/>guards + intent}
    R -- advice / trade / other user / out of scope --> G[generator<br/>fixed reply]
    R -- small talk --> C[general_chat]
    R -- asks for a person --> H[handoff tool]
    R -- question --> P[planner]
    P -- tool calls --> T[tools<br/>MCP + RAG]
    T --> F[reflector]
    F -- missing data, max 2 replans --> P
    F -- enough --> G2[generator<br/>answer + checks]
    P -- answers directly --> G2
    G2 -- 2 unanswered turns in a row --> H
    H --> K[(Kafka<br/>support queue)]
```

| Step | What it does |
| --- | --- |
| Guards (`app/agents/guards.py`) | Deterministic rules first (free, explainable), then the router's classifier for paraphrases. Advice (including market predictions), account actions, other customers' data and live or single-stock prices get a short fixed reply. [ADR-005](../docs/adr/ADR-005-input-guard-classifier.md) |
| Tools | MCP tools from the Java MCP server: `getUserAssets`, `getFundList`, `getFundDetail`, and `getIndexLevel` (latest S&P 500 or Nasdaq-100 close from FRED with changes computed by the product service; market context only, never compared with the simulated funds, see [ADR-006](../docs/adr/ADR-006-market-index-context.md)). The customer's id is injected by the server from the verified token and removed from the schema the model sees, so the model cannot ask for another user. `retrieve_from_reports` searches approved documents |
| Numbers (`app/services/tool_results.py`) | Portfolio totals, P/L and data dates are computed in code from the tool result; the generator must state that sentence unchanged |
| Citations (`app/services/citations.py`) | Each source read this turn is numbered; the model marks statements with `[n]`; the service appends footnotes (title, file, page or as-of date) and the disclaimer |
| Answer checks (`app/agents/answer_checks.py`) | Before anything is shown: advice wording in the answer, the computed totals sentence, citation numbers. A failing answer is replaced by a fixed reply that offers a human agent. The answer is sent once it has passed, not streamed token by token, so no unchecked text reaches the screen |
| Handoff (`app/tools/handoff.py`) | On request, or after two unanswered turns in a row, publishes the conversation to Kafka for the support service |

## Retrieval

- Documents are uploaded by staff with an **audience** (`public`, `customer`, `internal`) and must be
  **approved by a second person** (`rag:approve`) before the customer chat can retrieve them. Unlabelled or
  pending documents are invisible to customers (Qdrant payload filter, fail closed).
- Embeddings: Ollama `bge-m3`. Re-ranking: `BAAI/bge-reranker-v2-m3` cross-encoder, 12 candidates to 4 passages.
- A six-digit fund code in the question adds a search filtered to that fund's factsheet; naming a file
  retrieves that document.

## Reliability and cost

- Main model `gemini-3.5-flash-lite`, fallback `gemini-3.1-flash-lite`. (Until 2026-12-19 the config requested
  `gemini-2.5-flash`, which the API was serving as `gemini-3.5-flash-lite` in every logged call since
  2026-12-14, the final evaluation runs included; the config now names it directly.) A quota error (429) opens a circuit
  breaker that sends traffic to the fallback (1 minute for a per-minute limit, 10 minutes for the daily
  quota); other errors retry once, then fall back.
- Each MCP call opens its own session with a 30 s timeout; a chat turn is capped at 120 s and always ends
  with a reply, never an empty one.
- Every model call logs token usage (`LLM_USAGE` lines). At paid list prices (gemini-2.5-flash, $0.30 / $2.50 per
  million input / output tokens) a question the model handles costs about $0.003; questions answered by a guard
  cost nothing. The project runs on the Gemini free tier, so the actual cost is $0.

## API

All routes are under `/api/v1` and need `Authorization: Bearer <access token>` (signed by the Java user or
admin service, verified here with the same secret). The user is always taken from the token.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/chat/stream?query=&session_id=` | customer | Chat over SSE: `session_init`, tool progress, `checking`, the answer, `handoff`, `end` |
| POST | `/chat/invoke` | customer | Same, non-streaming |
| GET | `/users/{user_id}/sessions` | customer (own id only) | Conversation list |
| GET | `/conversations/{session_id}` | owner | Messages of one conversation |
| PUT / DELETE | `/sessions/{session_id}` | owner | Rename or delete a conversation |
| POST | `/reports/upload` | `rag:upload` | Upload a document with its audience (pending review) |
| GET | `/reports`, `/reports/{source}/content` | `rag:view` | List documents, read the indexed text for review |
| POST | `/reports/{source}/review` | `rag:approve`, not the uploader | Approve or reject |
| DELETE | `/reports`, `/reports/{source}` | `rag:delete` | Remove documents |
| POST | `/reports/search` | `rag:search` | Staff search, optionally as the customer would see it |
| POST | `/assist/{session_id}?refresh=` | support staff | Summary, the customer's mood and three suggested replies for a handed-over conversation. The mood is judged once and stored; suggestions that read like advice or promises are dropped |

## Run

The whole platform runs with Docker Compose from the repository root (see the [main README](../README.md)).
To run this service alone against that stack:

```bash
uv venv --python 3.11 && source .venv/bin/activate
uv pip install -r requirements.txt        # locked; edit requirements.in and re-run uv pip compile to change
export JWT_SECRET=... INTERNAL_SERVICE_TOKEN=... GOOGLE_API_KEY=... LLM_PROVIDER=gemini \
       POSTGRES_DB_URL=postgresql://postgres:<pw>@localhost:5432/financial_agent_db \
       OLLAMA_EMBEDDING_MODEL_NAME=bge-m3 GEMINI_MODEL_NAME=gemini-3.5-flash-lite
uvicorn app.main:app --port 8000          # API docs at http://localhost:8000/docs
```

Set `ANSWER_CHECK_MODE=log` to record answer-check failures without replacing the answer (for tuning only).

## Tests

```bash
pip install pytest pytest-asyncio pytest-mock
pytest -q        # 205 tests: guards, answer checks, identity on every route and tool, RAG access, citations, streaming, assist
```

Behaviour is measured separately with the [evaluation harness](../evaluation/README.md).

## Layout

```plaintext
app/
├── agents/     # LangGraph graph (basic_agent.py), input guards, answer checks
├── api/        # chat, sessions, history, documents, agent assist
├── core/       # settings, JWT auth, RAG access rules, LLM and embedding loaders, usage logging
├── services/   # streaming, MCP client, citations, tool-result parsing, assist and its store
└── tools/      # retrieval with re-ranking, handoff, memory
```
