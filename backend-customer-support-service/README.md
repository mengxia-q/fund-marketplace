# Customer Support Service

This service provides real-time customer support capabilities for the Fund Marketplace platform. It handles WebSocket connections for live chat and manages support session queues.

## ✨ Features

- **Handoff from the AI assistant**: consumes handoff events from Kafka (`customer-support-handoff`) and queues the conversation.
- **Priority queue**: fixed, explainable rules over what the customer wrote put payment problems and account-security issues first (`app/services/priority.py`); the console raises a conversation that has waited five minutes.
- **Live chat**: WebSockets between the customer and the agent; the agent sees the customer's AI conversation so far.
- **Customer context**: the serving agent (only) can see the customer's holdings, read from the asset service's internal API with a service token.
- **Access control**: customers and agents authenticate with the platform JWT; a customer can only reach their own sessions, and only support staff can accept, chat in or close a session. Closing records the outcome.

## 🛠️ Technology Stack

- **Python 3.11+**
- **FastAPI**: Asynchronous Web Framework.
- **WebSockets**: For real-time communication.
- **PostgreSQL**: Session and message persistence.
- **Kafka**: Event publishing (optional for analytics).

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL database (shared with AI Agent service recommended or separate).

### Installation

1. **Navigate to the service directory**
   ```bash
   cd backend-customer-support-service
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### Configuration

Create a `.env` file in this directory:

```dotenv
# Server
PORT=8002

# Database
DB_URL=postgresql://postgres:password@localhost:5432/financial_agent_db

# Security
JWT_SECRET=your_jwt_secret_key
jwt_algorithm=HS256
```

### Running the Service

```bash
# Production using Uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8002

# Development mode
uvicorn app.main:app --reload --port 8002
```

## 🔌 API Endpoints

| Method | Endpoint | Who | Description |
|--------|----------|-----|-------------|
| WS | `/ws/support/user/{session_id}` | customer (own session) | Live chat, customer side |
| WS | `/ws/support/admin` | support staff | Live chat, agent side |
| GET | `/api/support/queue` | support staff | Conversations waiting for an agent, with priority and reason |
| GET | `/api/support/active` | support staff | Conversations being served |
| POST | `/api/support/accept` | support staff | Take a conversation (a second accept gets 409) |
| POST | `/api/support/close` | support staff | Close with an outcome |
| GET | `/api/support/history/{session_id}` | support staff | AI conversation and support chat, merged |
| GET | `/api/support/history/user/{session_id}` | customer (own session) | Support chat history |
| GET | `/api/support/sessions/{session_id}/customer` | the serving agent | The customer's holdings |
| GET | `/api/support/summary` | support staff | Counts for the console header |

## 🗄️ Database Schema (PostgreSQL)

This service manages its own tables for support sessions and history.

### Core Tables

#### `sessions`
Tracks the lifecycle of a support request.

| Column | Description |
|--------|-------------|
| `session_id` | Unique Session ID (PK) |
| `user_id` | ID of the user requesting support |
| `status` | `AI_SERVICING`, `QUEUED_FOR_HUMAN`, `HUMAN_SERVICING`, `CLOSED` |
| `admin_id` | ID of the support agent (if assigned) |

#### `chat_history`
Unified storage for all messages in a support session.

| Column | Description |
|--------|-------------|
| `session_id` | Foreign Key to `sessions` |
| `sender_type` | `USER`, `AI`, `ADMIN` |
| `content` | The message content |
| `is_human` | Boolean flag indicating human involvement |


## 🧪 Unit Testing

WebSocket sessions, Kafka consumptions, and database logic are covered using the **Pytest** testing framework alongside `pytest-asyncio` for asynchronous endpoint verification. 

### Coverage Metrics
Our strict testing pipelines run automated async mock validations simulating high-throughput socket messaging:
- 33 tests: routes, WebSocket auth, access control, priority rules.

### Running Tests
Ensure your `.venv` is strictly active and run:

```bash
pytest --cov=app tests/
```

## 📄 License

[MIT](../LICENSE)
