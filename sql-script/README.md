# Database scripts

Docker Compose mounts these folders into the database containers' `docker-entrypoint-initdb.d`, so a fresh
`docker compose up` creates the schema and loads the demo data. They run only when the data volume is empty;
`docker compose down -v` resets everything.

| File | Database | Contents |
| --- | --- | --- |
| `mysql/01-schema.sql` | MySQL `fund_market` | Customers, staff accounts and roles (RBAC), fund products, NAV history, orders, holdings, scheduled jobs, market index closes (filled from FRED at runtime, empty in the dump) |
| `mysql/02-seed.sql` | MySQL `fund_market` | Synthetic demo data: 15 funds with daily NAVs up to 2026-12-16, 11 customers with holdings and order history, staff roles and permissions |
| `postgres/01-schema.sql` | PostgreSQL `financial_agent_db` | AI assistant conversations and messages, LangGraph checkpoints, customer-support sessions and chat history |

## Demo accounts

Every account's password is `demo1234`. All data is synthetic.

| Where | Username | Role |
| --- | --- | --- |
| Customer site | `user1` … `user11` | Customer with a portfolio |
| Staff console | `admin` | All permissions |
| Staff console | `support1` | Support agent: queue and live chat |
| Staff console | `compliance1` | Compliance reviewer: approves knowledge-base documents |
| Staff console | `usermanager` | Customer management |

The knowledge base (Qdrant) is loaded separately through the API, because documents go through upload and
second-person approval: `python3 scripts/seed_knowledge_base.py`.
