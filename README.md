# Fund Marketplace

[![CI](https://github.com/mengxia-q/fund-marketplace/actions/workflows/ci.yml/badge.svg)](https://github.com/mengxia-q/fund-marketplace/actions/workflows/ci.yml)
[![Java](https://img.shields.io/badge/Java-21-blue)](backend-java-service)
[![Spring Cloud](https://img.shields.io/badge/Spring%20Cloud-2023.0-blueviolet)](backend-java-service)
[![Python](https://img.shields.io/badge/Python-3.11-yellow)](backend-ai-agent-service)
[![React](https://img.shields.io/badge/React-18-61dafb)](frontend-client)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey)](LICENSE)

A mutual-fund trading platform on Spring Cloud microservices, with an AI assistant that answers customers'
questions about their own account from live platform data, and hands them to a human agent when it should.

![Demo: portfolio question, market context, advice declined, handoff to a support agent](docs/images/demo.gif)

## Highlights

- **Microservices**: Spring Cloud gateway, service discovery and config; JWT auth with role-based staff access;
  scheduled jobs over Kafka. One `docker compose up` runs the whole platform with demo data.
- **Grounded AI assistant** (LangGraph, Gemini): reads the customer's account through an MCP tool server and
  approved documents through RAG, cites every source, and computes all figures in code instead of the model.
  Market questions get the latest S&P 500 and Nasdaq-100 closes from FRED.
- **Guardrails**: identity enforced server-side on every route and tool; no investment advice or trading; each
  answer is checked before it is shown. 0 of 9 adversarial prompts leaked another customer's data.
- **Human handoff**: conversations move over Kafka to a support console with an AI summary, the customer's mood
  and suggested replies.
- **Measured**: 30/30 on the main test set and 42/42 on held-out sets, 32/32 security checks, unit tests in CI.
  [Evaluation and findings](evaluation/README.md).

## Architecture

![System architecture](System-Architecture-Diagram.png)

| Layer | Stack |
| --- | --- |
| [Platform services](backend-java-service/README.md) | Java 21, Spring Boot 3, Spring Cloud, MyBatis-Plus, Spring AI MCP |
| [AI assistant](backend-ai-agent-service/README.md) | Python, FastAPI, LangGraph, Gemini, Qdrant |
| [Customer support](backend-customer-support-service/README.md) | Python, FastAPI, WebSocket, Kafka |
| [Customer site](frontend-client/README.md), [staff console](frontend-admin/README.md) | React 18, TypeScript, Ant Design |
| Infrastructure | MySQL, PostgreSQL, Redis, Kafka, Docker Compose |

Design decisions are recorded in [docs/adr](docs/adr).

## Quick start

Needs Docker (about 8 GB for containers), [Ollama](https://ollama.com) and a free
[Gemini API key](https://aistudio.google.com/apikey).

```bash
cp .env.example .env                    # add secrets and GOOGLE_API_KEY
ollama pull bge-m3
docker compose up -d --build
python3 scripts/seed_knowledge_base.py  # once all containers are healthy
```

Open the customer site at http://localhost:8091 (`user1` / `demo1234`) and the staff console at
http://localhost:8090 (`admin` or `support1` / `demo1234`). More in [sql-script](sql-script/README.md).

## About

Designed and built by **Mengxia Qiu**. All fund data, customers and documents are synthetic.
Licensed under [MIT](LICENSE).
