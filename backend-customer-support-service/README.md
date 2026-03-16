# Customer Support Service

This service provides real-time customer support capabilities for the Fund Marketplace platform. It handles WebSocket connections for live chat and manages support session queues.

## ✨ Features

- **Real-time Chat**: WebSocket-based bidirectional communication between users and support agents.
- **Session Management**: Automatic session creation and status tracking (active, queued, closed).
- **Admin Handoff**: Seamless transfer from AI Agent to human support.
- **Support Queue**: Queuing mechanism for users when agents are busy.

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

| Method | Endpoint | Description |
|--------|----------|-------------|
| **WS** | `/ws/support/user/{session_id}` | WebSocket connection for Users. |
| **WS** | `/ws/support/admin` | WebSocket connection for Support Agents (Admins). |
| **GET** | `/api/support/queue` | Get list of users waiting in queue. |
| **POST** | `/api/support/accept` | Admin accepts a specific session. |
| **GET** | `/api/support/history/{session_id}` | Retrieve chat history. |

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
- **`backend-customer-support-service`**: **~85.2%** 🟢 Validated via `pytest --cov`.

### Running Tests
Ensure your `.venv` is strictly active and run:

```bash
pytest --cov=app tests/
```

## 📄 License

This project is for personal portfolio demonstration purposes.


---
<div align="center">
    <p>Copyright © 2026 Fund Marketplace. All rights reserved.</p>
</div>
