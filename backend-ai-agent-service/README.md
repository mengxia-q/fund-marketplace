
# Financial AI Agent with LangGraph and RAG

This project is a full-stack, conversational AI application designed for financial analysis. It leverages a sophisticated agent built with LangGraph that can answer complex financial queries by retrieving real-time data, searching through uploaded documents (RAG), and remembering user preferences.

The backend is built with **Python, FastAPI, and LangGraph**.



## ✨ Features

- **Conversational AI Agent**: A multi-step agent that can plan, execute tools, and reflect on results to provide comprehensive answers.
- **Real-time Streaming**: Watch the agent "think" with real-time streaming of its internal state, tool calls, and final answer.
- **Retrieval-Augmented Generation (RAG)**: Upload your own financial reports (PDFs, TXT) and the agent will use them to answer questions.
- **Hybrid Tool Use**: The agent can fetch live stock prices, retrieve data from financial statements, search the web, and query uploaded documents.
- **Persistent Memory**: The agent remembers user preferences and conversation history across sessions using a PostgreSQL database.
- **Multi-User & Session Management**: Supports different users and keeps conversation histories separate.

- **Flexible LLM Backend**: Easily switch between local models (via Ollama), OpenAI, and Google Gemini.

## 📸 Visual Capabilities

<div align="center">
  <table>
    <tr>
      <td align="center"><strong>Intelligent Chat</strong></td>
      <td align="center"><strong>RAG Documentation</strong></td>
    </tr>
    <tr>
      <td><img src="../docs/images/client-ai-agent.png" width="300" alt="AI Chat"/></td>
      <td><img src="../docs/images/admin-rag.png" width="400" alt="RAG"/></td>
    </tr>
  </table>
</div>

---

## 🏛️ Architecture

The AI Agent service is built around a **LangGraph state machine** that orchestrates intent classification, tool execution, reflection, and response generation. It connects to external APIs, an MCP server for platform data, and a Qdrant vector store for RAG.

![AI-Agent-Architecture-Diagram](AI-Agent-Architecture-Diagram.png)

- **Backend API**: A **FastAPI** server that exposes endpoints for chat, document management, and session history.
- **LangGraph Agent**: The core of the application. It uses a state machine to orchestrate a cycle of planning, tool execution, and reflection.
- **Tools**: The agent has access to a set of tools, including live data fetching, web search, and a RAG retriever.
- **Vector Store**: **Qdrant** is used to store vector embeddings of uploaded documents for efficient similarity search (RAG).
- **Database**: **PostgreSQL** stores conversation history and the agent's memory (checkpoints), ensuring conversations can be paused and resumed.
- **LLM Provider**: Configurable to use local models via **Ollama**, **OpenAI**, or **Google Gemini**.

---

## 🧠 Agent Intent Recognition

The agent uses a **three-stage intent classification** system to efficiently route user requests. An LLM-powered router node classifies each incoming message into one of three intents:

| Intent | Description | Route |
|--------|-------------|-------|
| `query` | Any question requiring data lookup, analysis, or tool use (stock prices, fund info, financial analysis, user assets, etc.) | Planner → Tools → Reflector → Generator |
| `talk_human` | User explicitly requests human support or customer service | Human Trigger → Kafka Handoff |
| `general_chat` | Greetings, small talk, or non-financial casual conversation | Direct chat response |

For `query` intents, the **Planner** node selects the appropriate tools from four categories:

1. **Internal System (MCP)** — Platform data from the fund marketplace via MCP protocol:
   - `getUserAssets`: User's holdings and portfolio
   - `getFundList`: Fund listings, rankings, market overview
   - `getFundDetail`: Detailed info for a specific fund

2. **External Market Data** — Real-time data from external APIs:
   - `get_stock_price`: Live stock/ticker prices
   - `get_financial_statements`: Annual financial statements
   - `web_search`: Recent news (last resort)

3. **Knowledge Base (RAG)** — Uploaded internal reports:
   - `retrieve_from_reports`: Search uploaded financial documents

4. **User Memory** — Preference management:
   - `save_memory` / `recall_memories`: Persistent user preferences

After tool execution, a **Reflector** node validates whether the results are sufficient. If not, it triggers a re-planning loop. Once data is sufficient, the **Generator** node synthesizes the final response.

```
User Message → Router (Intent) → Planner → Tools → Reflector → Generator → Response
                                    ↑                    |
                                    └── REPLAN ──────────┘
```

---

## 📚 RAG Pipeline

The Retrieval-Augmented Generation (RAG) pipeline allows the agent to answer questions based on uploaded financial documents.

### How It Works

1. **Document Upload**: Users upload PDF or TXT files via the `/api/v1/reports/upload` endpoint.
2. **Chunking & Embedding**: Documents are split into chunks and embedded using the configured embedding model (Ollama `nomic-embed-text` or OpenAI `text-embedding-3-small`).
3. **Vector Storage**: Embeddings are stored in **Qdrant** for efficient similarity search.
4. **Retrieval**: When the agent's planner calls `retrieve_from_reports`, the tool performs a vector similarity search to retrieve the top 10 candidate chunks.
5. **Re-Ranking**: A **CrossEncoder re-ranker** (`BAAI/bge-reranker-v2-m3`) scores each candidate against the query and selects the top 3 most relevant chunks.
6. **Generation**: The re-ranked results are passed to the generator node, which synthesizes them into a coherent response.

### RAG Priority

The planner prompt instructs the LLM to **always check `retrieve_from_reports` first** for analytical or complex questions, ensuring that uploaded internal documents are prioritized over web search.

---

## 🛠️ Technology Stack

### Backend
- **Framework**: FastAPI
- **Orchestration**: LangGraph, LangChain
- **Database**: PostgreSQL (for chat history & agent checkpoints)
- **Vector Store**: Qdrant
- **LLM Serving**: Ollama (local), OpenAI, Google Gemini
- **Dependencies**: `uvicorn`, `langchain`, `langgraph`, `fastapi`, `psycopg`, `qdrant-client`, etc. (see `requirements.txt`)



---

## 🚀 Getting Started

### 1. Prerequisites

- **Python**: 3.10+

- **Docker**: Required for running local instances of PostgreSQL and Qdrant.
- **Ollama**: (Recommended) Install and run Ollama to serve local LLMs.
  - Pull the required models:
    ```bash
    ollama pull mistral:7b
    ollama pull nomic-embed-text:v1.5
    ```

### 2. Environment Setup

**a. Clone the Repository**
```bash
git clone https://github.com/your-username/FastAPI-LangGraph.git
cd FastAPI-LangGraph
```

**b. Launch Dependencies with Docker**
A `docker-compose.yml` file is the recommended way to run the required database and vector store. If you don't have one, you can create it:
```yaml
# docker-compose.yml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: financial_agent_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: your_postgres_password # Change this
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
    volumes:
      - qdrant_data:/qdrant/storage

volumes:
  postgres_data:
  qdrant_data:
```
Then, launch the services:
```bash
docker-compose up -d
```

**c. Configure Environment Variables**
Copy the example `.env` file and customize it.
```bash
cp .env.example .env
```
Edit the `.env` file to match your setup (especially the PostgreSQL password).

```dotenv
# .env

# --- LLM & Embedding Settings ---
# Use "ollama" for local models or "openai" for OpenAI's API
LLM_PROVIDER="ollama"
EMBEDDING_PROVIDER="ollama"

# Ollama Settings (if used)
OLLAMA_BASE_URL="http://localhost:11434"
OLLAMA_MODEL_NAME="mistral:7b"
OLLAMA_EMBEDDING_MODEL_NAME="nomic-embed-text:v1.5"

# OpenAI Settings (if used)
# OPENAI_API_KEY="your-openai-api-key"
# OPENAI_MODEL_NAME="gpt-4o"

# Gemini Settings (if used)
# GOOGLE_API_KEY="your-google-api-key"
# GEMINI_MODEL_NAME="gemini-1.5-flash"

# --- Database & Vector Store ---
POSTGRES_DB_URL="postgresql://postgres:your_postgres_password@localhost:5432/financial_agent_db" # Change password
QDRANT_URL="http://localhost:6333"
QDRANT_COLLECTION_NAME="financial_reports"

# --- LangSmith Tracing (Optional) ---
# LANGCHAIN_TRACING_V2="true"
# LANGCHAIN_API_KEY="your-langsmith-api-key"
# LANGCHAIN_PROJECT="Financial AI Agent"
```

### 3. Backend Setup

**a. Create a virtual environment and install dependencies:**
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**b. Set up the database tables:**
This command creates tables for conversation history and LangGraph checkpoints.
```bash
python create_table.py
python setup_db.py
```

**c. Run the FastAPI server:**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
The API will be available at `http://localhost:8000`.



### 5. Usage

1.  Open your browser to `http://localhost:8000/docs` to view the Swagger UI.
2.  Use the API endpoints to interact with the agent, upload documents, and manage sessions.
3.  For chat interaction, you can use the `/api/v1/chat/invoke` endpoint or stream responses via `/api/v1/chat/stream`.

### 6. Data Maintenance (Dynamic Test Data Generation)

If you have paused development for a while and your database's `fund_net_value_history` and `user_asset` tables are outdated compared to the real-world calendar date, you can run the dynamic generator script to automatically bridge the gap.

1.  Navigate to the root directory `fund-marketplace`.
2.  Activate the AI backend virtual environment:
    ```bash
    source backend-ai-agent-service/.venv/bin/activate
    ```
3.  Run the generator script. It connects directly to the DB, finds the latest date, and simulates trading data up to `today()`:
    ```bash
    python scripts/dynamic_sql_generator.py
    ```
4.  Execute the newly generated `sql-script/dynamic_update_test_data.sql` file in your MySQL database to restore continuity.

---

## 🔌 API Endpoints

### Chat
- `POST /api/v1/chat/invoke`: **Non-stream Chat** - Single-turn chat interaction.
- `GET /api/v1/chat/stream`: **Streaming Chat** - Stream the agent's response using Server-Sent Events (SSE).

### RAG & Documents
- `POST /api/v1/reports/upload`: **Upload Document** - Upload a PDF or TXT file to the RAG vector store.
- `GET /api/v1/reports`: **List Documents** - Get a list of all indexed documents.
- `DELETE /api/v1/reports`: **Clear All Documents** - Remove all documents from the vector store.
- `DELETE /api/v1/reports/{source}`: **Delete Document** - Remove a specific document.
- `POST /api/v1/reports/search`: **Vector Search** - Perform a similarity search on indexed documents.

### Sessions & History
- `GET /api/v1/conversations/{session_id}`: **Get History** - Retrieve message history for a session.
- `GET /api/v1/users/{user_id}/sessions`: **List Sessions** - Get all sessions for a user.
- `PUT /api/v1/sessions/{session_id}/title`: **Update Title** - Update the title of a session.
- `DELETE /api/v1/sessions/{session_id}`: **Delete Session** - Delete a session.

## 📁 Project Structure

```
.
├── app/                    # FastAPI backend source code
│   ├── api/                # API endpoint definitions (routers)
│   ├── agents/             # LangGraph agent definitions
│   ├── core/               # Core logic (config, dependencies, loaders)
│   ├── services/           # Business logic for agents and chat
│   ├── schemas/            # Pydantic data models
│   ├── tools/              # Agent tools (RAG, web search, etc.)
│   └── main.py             # FastAPI application entrypoint
├── ragDoc/                 # Default directory for uploaded RAG documents
├── create_table.py         # Script to create PostgreSQL tables for chat history
├── setup_db.py             # Script to set up LangGraph checkpoint tables
├── requirements.txt        # Python dependencies
└── docker-compose.yml      # Docker configuration for dependencies (if created)
```

## 🗄️ Database Schema (PostgreSQL)

The AI Agent service uses PostgreSQL to store conversation history and user profiles.

### Core Tables

#### `user_conversations`
Stores metadata for each chat session.

| Column | Type | Description |
|--------|------|-------------|
| `id` | SERIAL | Primary Key |
| `user_id` | TEXT | User Identifier |
| `session_id` | TEXT | Unique Session ID |
| `title` | TEXT | Conversation title (auto-generated) |
| `created_at` | TIMESTAMPTZ | Creation timestamp |
| `updated_at` | TIMESTAMPTZ | Last update timestamp |

#### `messages`
Stores individual messages within a session.

| Column | Type | Description |
|--------|------|-------------|
| `id` | SERIAL | Primary Key |
| `session_id` | TEXT | Foreign Key to `user_conversations` |
| `role` | TEXT | `user`, `assistant`, `system`, or `tool` |
| `content` | TEXT | The message text |
| `metadata` | JSONB | Additional data (e.g., token usage) |

#### `user_profiles`
Optional table for user-specific settings.

| Column | Type | Description |
|--------|------|-------------|
| `user_id` | TEXT | Unique User ID |
| `display_name` | TEXT | User's display name |
| `email` | TEXT | User's email |

### LangGraph Checkpoints
*Note: LangGraph automatically manages its own tables (e.g., `checkpoints`, `writes`) for persisting agent state.*


## 🧪 Unit Testing

The LangGraph architecture and FastAPI endpoints are tested using the **Pytest** framework. Mocking is utilized to simulate LLM responses and isolate logic.

### Coverage Metrics
- **`backend-ai-agent-service`**: **~87%** 🟢 Validated via `pytest --cov`. (This combined with the Customer Support service averages to ~86% for Python logic).

### Running Tests & Coverage Reports
Ensure your `.venv` is strictly active and execute the tests with a detailed CLI coverage report:

```bash
pytest --cov=app tests/
```

## 📄 License

This project is open-sourced under the MIT License - see the [LICENSE](LICENSE) file for details.
This project is for personal portfolio demonstration purposes.


---
<div align="center">
    <p>Copyright © 2026 Fund Marketplace. All rights reserved.</p>
</div>
