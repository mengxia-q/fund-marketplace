# Customer site

The customer-facing web app: browse funds, trade, follow the portfolio and ask the AI assistant.
Desktop-first, responsive down to phone width.

![Portfolio](../docs/images/client-portfolio.png)

## Pages

![Market index closes on the Markets page](../docs/images/client-market-indices.png)

| Route | Page | Notes |
| --- | --- | --- |
| `/` | Markets | Performance ranking by period (1W to YTD), S&P 500 and Nasdaq-100 daily closes as market context, all funds with 30-day sparklines, search and type filter |
| `/fund/:id` | Fund detail | NAV history chart, returns by period, buy and sell panel |
| `/portfolio` | Portfolio | Totals, holdings with trend and weight, allocation by fund type |
| `/orders` | Orders | Order history; orders are priced at the next NAV |
| `/chat` | Assistant | Streaming answers (SSE) with citations, tool progress, starter questions, live handoff to a human agent over WebSocket. `/chat?topic=portfolio\|fund\|orders` opens a new conversation on that topic |
| `/login`, `/register` | Sign in | JWT access token with silent refresh on 401 |

## Stack

React 18, TypeScript, Vite (rolldown), Ant Design 5, ECharts, Zustand (auth state), Axios, react-markdown.

```plaintext
src/
├── api/        # REST clients (product, asset, order, user)
├── components/ # TradePanel, FundCard, Sparkline, TrendChart, IndexStrip, RequireAuth
├── hooks/      # fund histories, count-up animation, breakpoint
├── layouts/    # top bar and footer
├── pages/      # Markets, FundDetail, Portfolio, Orders, Chat, Login, Register, Profile
├── store/      # auth store (Zustand)
└── utils/      # request (token refresh), number/date formatting, return calculations
```

## Develop

```bash
npm install
npm run dev     # http://localhost:3001, proxies /api to the gateway on :9999
npm test        # Vitest: 12 tests (formatting, returns, auth store, fund card)
npm run build
```

In Docker Compose the app is built and served by Nginx on http://localhost:8091, which proxies API and WebSocket
traffic to the gateway.
