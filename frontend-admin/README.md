# Staff console

One web app for platform staff. What each person sees depends on their role and permissions, which come from the
staff RBAC tables in the admin service and are carried in the JWT.

![Staff console overview](../docs/images/admin-overview.png)

## Areas

| Route | Area | Permission | What it does |
| --- | --- | --- | --- |
| `/admin` | Overview | any admin role | Customers, funds, net flow, documents awaiting review, support queue; order flow and biggest NAV moves |
| `/admin/funds` | Funds | `fund:view` | Fund catalogue with NAV trend |
| `/admin/orders` | Orders | `order:view` | All orders, filtered by status |
| `/admin/customers` | Customers | `user:view` | Customer list and holdings (no password hashes leave the server) |
| `/admin/knowledge` | Knowledge base | `rag:view` | Upload documents with an audience (public, customer, internal); a second person with `rag:approve` reviews the indexed text and approves or rejects it before customers can retrieve it |
| `/support` | Support inbox | `support:chat` | Handoff queue sorted by priority (payment and account-security issues first), live chat with the customer, the AI conversation so far and the customer's holdings |

Demo accounts (password `demo1234`): `admin` (everything), `support1` (support inbox), `compliance1`
(knowledge-base review), `usermanager` (customers).

![Knowledge base review: a second person approves each document before customers can retrieve it](../docs/images/admin-knowledge.png)

## Stack

React 18, Vite, Ant Design 5, ECharts, Axios, React Router.

```plaintext
src/
├── components/ # Shell (sidebar, role switch), Sparkline, shared bits
├── lib/        # API client with token refresh, auth and permission helpers, data hooks, formatting
└── pages/
    ├── admin/  # Overview, Funds, Orders, Customers, Knowledge
    └── support/# Inbox
```

## Develop

```bash
npm install
npm run dev     # http://localhost:3000, proxies /api to the gateway (GATEWAY=http://host:9999 to override)
npm test        # Vitest: 5 tests (auth helpers, formatting)
npm run build
```

In Docker Compose the console is served by Nginx on http://localhost:8090.
