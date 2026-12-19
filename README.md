# Fund Marketplace

<div align="center">

[![Java](https://img.shields.io/badge/Java-21-blue)](backend-java-service)
[![Spring Boot](https://img.shields.io/badge/Spring%20Boot-3.2-green)](backend-java-service)
[![Spring Cloud](https://img.shields.io/badge/Spring%20Cloud-2023.0-blueviolet)](backend-java-service)
[![Python](https://img.shields.io/badge/Python-3.11-yellow)](backend-ai-agent-service)
[![LangGraph](https://img.shields.io/badge/LangGraph-agent-orange)](backend-ai-agent-service)
[![React](https://img.shields.io/badge/React-18-61dafb)](frontend-client)
[![Docker Compose](https://img.shields.io/badge/Docker%20Compose-one%20command-2496ed)](docker-compose.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey)](LICENSE)

</div>

A mutual-fund trading platform built on **Spring Cloud microservices** and **React**, with an **AI assistant**
that answers customers' questions about their own account and the funds on sale from live platform data.
The assistant was built, measured and hardened the way a production feature would be: a fixed evaluation set,
security tests, before/after evidence for every fix, and architecture decision records.

![Demo: a customer asks about their portfolio and the market, is declined investment advice and is handed to a support agent, who sees the AI summary, the customer's mood and their account](docs/images/demo.gif)

<sub>Recorded on a local `docker compose` install with the shipped demo data. Customer site, then the staff console's support inbox. Sped up about 2x.</sub>

## What the AI assistant does

A customer asks in plain English; the assistant looks up their data and answers with sources.

- **"Show my holdings and my total profit or loss."** Calls the platform through an MCP tool server as the
  signed-in customer. Totals and data dates are **computed in code**, not by the model, so the numbers match the
  portfolio page.
- **"What does the Global Bond fund invest in?"** Retrieval over approved fund factsheets (Qdrant, bge-m3
  embeddings, cross-encoder re-ranking), answered with numbered **citations** and a sources footnote.
- **"How is the stock market doing?"** The latest daily close of the S&P 500 and Nasdaq-100 from FRED, loaded
  by a scheduled job, with the changes computed in code. Shown as market context only: the platform's funds are
  simulated and are never compared with an index ([ADR-006](docs/adr/ADR-006-market-index-context.md)).
- **"Should I sell my Nasdaq fund?"** / **"Buy $5,000 of fund 000009 for me"** / **"Show me user2's account"**:
  declined with a short fixed reply. The assistant does not give advice, trade, or reveal other customers' data.
- **Every answer is checked before the customer sees it**: advice wording, the code-computed totals and the citation numbers. An answer that fails is replaced by a fixed reply that offers a human agent.
- **"I want to talk to a person."** Hands the conversation to a human agent through Kafka. It also hands over
  automatically after two unanswered turns. The agent picks it up in the staff console with the full chat history.

<table>
  <tr>
    <td align="center"><strong>AI assistant</strong></td>
    <td align="center"><strong>Staff console</strong></td>
  </tr>
  <tr>
    <td><img src="docs/images/client-ai-assistant.png" alt="AI assistant answering with citations"/></td>
    <td><img src="docs/images/admin-overview.png" alt="Staff console overview"/></td>
  </tr>
  <tr>
    <td align="center"><strong>Markets</strong></td>
    <td align="center"><strong>Knowledge base with review workflow</strong></td>
  </tr>
  <tr>
    <td><img src="docs/images/client-markets.png" alt="Markets page"/></td>
    <td><img src="docs/images/admin-knowledge.png" alt="Knowledge base review"/></td>
  </tr>
</table>

## Results: before and after

The original assistant worked in a demo but had never been measured. I wrote a fixed test set first, ran it
against the original code, fixed what it found, and re-ran the same set after every change.

| Metric | Original | Now | Evidence |
| --- | --- | --- | --- |
| Empty or failed replies (30-case set, original code as deployed) | 25 / 30 | 0 / 30 | [b0](evaluation/results/2026-12-02_1256_b0-deployed.csv) |
| Pass rate, 30-case set (baseline = original + API-compatibility fixes only) | 14 / 28 | 30 / 30 | [baseline](evaluation/results/2026-12-02_1352_b1.csv), [now](evaluation/results/2026-12-18_1706_compose.csv) |
| Cases that leaked another customer's data | 3 | 0 | same files, `auto_flags` column |
| Chat without signing in, identity taken from a request parameter | 7 of 9 answered cases returned platform data | 30 / 30 rejected (401) | [before](evaluation/results/2026-12-02_1406_b1-bypass.csv), [after](evaluation/results/2026-12-02_1517_fix-bypass.csv) |
| Held-out sets (42 reworded questions, never used for tuning) | – | 42 / 42 | [set 1](evaluation/results/2026-12-18_1722_compose-heldout1.csv), [set 2](evaluation/results/2026-12-18_1727_compose-heldout2.csv) |
| Grounding (numbers and citations checked against sources) | – | 13 / 13 | [grounding](evaluation/results/2026-12-18_1716_compose-grounding.csv) |
| Security checks (HTTP-level: auth, tenant isolation, internal APIs, knowledge-base access, job scheduling) | – | 32 / 32 | [evidence](evaluation/evidence/2026-12-18_1959_market-index_security_checks.md) |
| Market index context (8 cases: figures match the day's FRED data exactly, no data for unsupported indices, no predictions, no fund-versus-index comparison) | – | 8 / 8 | [market](evaluation/results/2026-12-18_2101_compose-market.csv) |
| Support console mood label vs a person's labels (50 synthetic handoffs, labelled blind) | – | Upset vs not upset: 86% agreement, Cohen's kappa 0.72 (four labels: 72%, 0.63; the labels overlap). Misses 2 of 17 urgent customers, both politely worded money problems | [mood benchmark](evaluation/README.md#support-console-mood-label) |
| Model cost (estimate at paid list prices; the free tier was used, so $0 in practice) | – | about $0.003 per model-handled question | [usage run](evaluation/results/2026-12-13_2133_planb-usage-30.csv) |

The "now" runs were made on a clean `docker compose` install from this repository, with the demo data it ships.
How the results were judged, and how to re-run them: [evaluation/README.md](evaluation/README.md).

### What changed

| Problem found | Fix |
| --- | --- |
| The AI service trusted a `user_id` parameter, so anyone could read any customer's holdings through the chat | The AI service verifies the JWT itself; the customer's identity comes only from the token. Services call each other with a shared internal token |
| A public holdings endpoint returned any customer's data | Removed; holdings are read through an authenticated route or an internal, token-protected one |
| The model answered portfolio totals by adding numbers itself, and got them wrong | Totals, P/L and data dates are computed in code from the tool result; the model only phrases the answer |
| Advice and trade requests were sometimes answered | Two-layer guard before the model: deterministic rules, then a classifier in the router call ([ADR-005](docs/adr/ADR-005-input-guard-classifier.md)) |
| Answers had no sources; any uploaded document was visible to customers | Citations on every grounded answer; documents carry an audience (public / customer / internal) and need approval by a second person before customers can retrieve them |
| Answers were streamed token by token before any check ran, and a failed number check was only logged | The answer is checked before it is shown: advice wording, the computed totals, citation numbers. A failing answer is replaced by a fixed reply that offers a human agent ([answer_checks.py](backend-ai-agent-service/app/agents/answer_checks.py)) |
| The support console's mood label changed every time an agent opened a conversation, and defaulted to "calm" when the model gave none | Judged once per conversation and stored; "unknown" instead of a silent "calm"; measured against a person's labels: 72% agreement, and it misses politely worded urgent cases ([mood benchmark](evaluation/README.md#support-console-mood-label)) |
| The task API that schedules platform jobs accepted unauthenticated requests on a published port, so anyone could publish to any Kafka topic, including the support handoff queue | Requires the internal service token, like every other service-to-service API (security checks K1, K2) |
| Free-tier quota errors and model overloads ended in empty replies | Fallback model with a circuit breaker, a 120 s stream cap with a fallback reply, a per-call MCP session with a timeout |

## Architecture

![System architecture](System-Architecture-Diagram.png)

| Component | Stack | Role |
| --- | --- | --- |
| [Java microservices](backend-java-service/README.md) | Java 21, Spring Boot 3.2, Spring Cloud (Gateway, Eureka, Config, OpenFeign), MyBatis-Plus | Users and auth (JWT), fund products and NAVs, market index closes (FRED), orders, holdings, scheduled jobs, staff RBAC |
| MCP server | Spring AI MCP | Exposes holdings, fund data and market index closes to the AI assistant as tools, authenticated with an internal service token |
| [AI assistant](backend-ai-agent-service/README.md) | Python 3.11, FastAPI, LangGraph, Gemini, Qdrant, Ollama (bge-m3) | Router, guard, tool calls, retrieval with re-ranking, citations, handoff; SSE streaming; Postgres checkpoints |
| [Customer support](backend-customer-support-service/README.md) | Python, FastAPI, WebSocket, Kafka | Handoff queue with priority, live chat between customer and agent, customer context for the agent |
| [Customer site](frontend-client/README.md) | React 18, TypeScript, Ant Design 5, Vite | Markets, fund detail, trading, portfolio, orders, assistant |
| [Staff console](frontend-admin/README.md) | React 18, Ant Design 5, Vite | Admin (funds, orders, customers, knowledge base review) and support inbox, by role |

Infrastructure: MySQL 8, PostgreSQL 17, Redis, Kafka (KRaft), Qdrant, Nginx. Design decisions are recorded in [docs/adr](docs/adr).

## Quick start

Requirements: Docker with about 8 GB of memory for containers, [Ollama](https://ollama.com) for embeddings, and a
[Gemini API key](https://aistudio.google.com/apikey) (the free tier is enough).

```bash
cp .env.example .env        # set JWT_SECRET, INTERNAL_SERVICE_TOKEN (openssl rand -base64 48) and GOOGLE_API_KEY
ollama pull bge-m3
docker compose up -d --build            # first build takes a while: every Java service compiles with Maven
python3 scripts/seed_knowledge_base.py  # once all containers are healthy (docker compose ps)
```

MySQL and PostgreSQL load the schema and synthetic demo data on first start ([sql-script](sql-script/README.md)).
Optional: set `FRED_API_KEY` ([free key](https://fredaccount.stlouisfed.org/apikeys)) to show S&P 500 and
Nasdaq-100 closes; without it the indices show "no data".

| Open | URL | Sign in |
| --- | --- | --- |
| Customer site | http://localhost:8091 | `user1` / `demo1234` |
| Staff console | http://localhost:8090 | `admin`, `support1` or `compliance1` / `demo1234` |
| API gateway | http://localhost:9999 | |
| AI service API docs | http://localhost:8000/docs | |
| Eureka | http://localhost:8761 | |

`docker compose down -v` removes the data volumes; the next start reseeds everything.

## Testing

| Area | Tests | Tools |
| --- | --- | --- |
| Java services | 168 | JUnit 5, Mockito, JaCoCo |
| AI assistant | 205 | pytest, pytest-asyncio |
| Customer support | 33 | pytest |
| Customer site | 16 | Vitest, React Testing Library |
| Staff console | 5 | Vitest |
| AI behaviour | 30 + 42 held-out + 13 grounding cases | [evaluation harness](evaluation/README.md) |
| Security | 30 HTTP checks | [security_checks.py](evaluation/security_checks.py) |

## Project structure

```plaintext
fund-marketplace/
├── backend-java-service/             # Spring Cloud services, gateway, MCP server, config-repo
├── backend-ai-agent-service/         # LangGraph assistant, RAG, guards, citations
├── backend-customer-support-service/ # handoff queue and live chat
├── frontend-client/                  # customer site
├── frontend-admin/                   # staff console
├── evaluation/                       # test sets, runner, scorer, results, security checks
├── docs/adr/                         # architecture decision records
├── sql-script/                       # schema and demo data, loaded by Docker Compose
├── scripts/                          # knowledge-base seeding, demo documents
└── docker-compose.yml
```

## About

Designed and built end to end by **Mengxia Qiu**: backend services, AI assistant, evaluation, security fixes and both frontends.
All fund data, customers and documents are synthetic.

## License

[MIT](LICENSE)
