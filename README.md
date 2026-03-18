# Fund Marketplace

<div align="center">

[![License](https://img.shields.io/github/license/your-username/fund-marketplace)](LICENSE)
[![Java](https://img.shields.io/badge/Java-21-blue)](backend-java-service)
[![Spring%20Boot](https://img.shields.io/badge/Spring%20Boot-3.2.5-green)](backend-java-service)
[![Spring%20Cloud](https://img.shields.io/badge/Spring%20Cloud-2023.0.1-blueviolet)](backend-java-service)
[![Python](https://img.shields.io/badge/Python-3.11-yellow)](backend-ai-agent-service)
[![Docker](https://img.shields.io/badge/Docker-Supported-critical)](docker-compose.yml)

</div>

## 🏗️ System Architecture

![System-Architecture-Diagram](System-Architecture-Diagram.png)

## 📋 Project Overview

Fund Marketplace is a distributed financial trading platform built on microservices architecture. It combines a robust **Java Spring Cloud** backend for core trading business with a **Python AI Agent** service for intelligent user interaction.

The platform provides features such as:
- **Fund Trading**: Product management, order processing, and asset calculation.
- **Smart Assistant**: Conversational AI for financial queries and reports analysis (RAG).
- **Customer Support**: Real-time human/AI support via WebSocket.
- **Admin Dashboard**: a comprehensive management UI for administrators.

## 📸 Interface Preview

<div align="center">

<table align="center">
  <tr>
    <td align="center"><strong>Client - Market Overview</strong></td>
    <td align="center"><strong>Client - AI Intelligent Assistant</strong></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/client-markets.png" width="300" alt="Client Market"/></td>
    <td align="center"><img src="docs/images/client-ai-agent.png" width="300" alt="Client AI Chat"/></td>
  </tr>
  <tr>
    <td align="center"><strong>Admin - Dashboard</strong></td>
    <td align="center"><strong>Admin - RAG Knowledge Base</strong></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/admin-dashboard.png" width="400" alt="Admin Dashboard"/></td>
    <td align="center"><img src="docs/images/admin-rag.png" width="400" alt="Admin RAG"/></td>
  </tr>
</table>

</div>


### Key Components

| Component | Tech Stack | Description | Documentation |
|-----------|------------|-------------|---------------|
| **Java Microservices** | Spring Cloud, Java 21 | Core business logic (User, Order, Asset, Product services). | [Read More](backend-java-service/README.md) |
| **AI Agent Service** | Python, LangGraph | Conversational AI, RAG, and financial tools. | [Read More](backend-ai-agent-service/README.md) |
| **Customer Support** | Python, FastAPI | Real-time WebSocket chat and support queue management. | [Read More](backend-customer-support-service/README.md) |
| **Admin Frontend** | React, Ant Design 5 | Management console for administrators. | [Read More](frontend-admin/README.md) |
| **Client Frontend** | React, Ant Design Mobile | User-facing portal for fund trading. | [Read More](frontend-client/README.md) |

## 🛠️ Technology Stack

| Layer | Technologies |
|-------|--------------|
| **Frontend** | **React 18/19**, **Vite**, **Ant Design 5** (Admin), **Ant Design Mobile** (Client), Redux Toolkit/Zustand |
| **Backend (Java)** | **Java 21**, **Spring Boot 3.2**, **Spring Cloud** (Eureka, Gateway, Config, OpenFeign), MyBatis-Plus |
| **Backend (AI/Python)** | **Python 3.11**, **FastAPI**, **LangChain**, **LangGraph**, **Ollama**, **OpenAI/Gemini** |
| **Infrastructure** | **Docker Compose**, **MySQL 8.0**, **PostgreSQL** (Vector/Chat), **Redis**, **Kafka**, **Qdrant** |

## 🔌 API Overview

This platform exposes a comprehensive set of RESTful APIs, WebSocket endpoints, and MCP tools across its backend services.

| Domain | Endpoint Summary | Detailed Documentation                                                         |
|--------|-------------------|--------------------------------------------------------------------------------|
| **Java Core Services** | **46 REST Endpoints** across 6 microservices (User, Product, Order, Asset, Admin, Task) + **3 MCP Tools** for AI agent integration. | [Java API Specs](backend-java-service/README.md#-api-endpoints)                |
| **Python AI Agent Service** | **11 Endpoints** covering chat (invoke/stream), RAG document management, and session history. | [AI Agent API Specs](backend-ai-agent-service/README.md#-api-endpoints)        |
| **Python Customer Support** | **5 Endpoints** including 2 WebSocket channels (user/admin) and 3 REST APIs for queue, session accept, and chat history. | [Support API Specs](backend-customer-support-service/README.md#-api-endpoints) |


## 🛡️ Quality & Testing

This project employs an enterprise-grade testing strategy ("Hub and Spoke" model) ensuring reliability across all microservices and frontends.

| Domain | Tech Stack | Coverage Highlights | Detailed Documentation                                              |
|--------|------------|---------------------|---------------------------------------------------------------------|
| **Java Core Services** | `JUnit 5`, `Mockito`, `Jacoco` | **~85.4% Average Service Layer Coverage** across all core business modules. Extensively covers cache, API, and error branches. | [Java Specs](backend-java-service/README.md#-unit-testing--coverage) |
| **Python Services** | `Pytest`, `pytest-asyncio` | **~86.1% Average Test Coverage** (`ai-agent`: ~87%, `customer-support`: ~85.2%) across AI logic, endpoints, and asynchronous pipelines. | [Python Specs](backend-ai-agent-service/README.md#-unit-testing)    |
| **Frontend Clients** | `Vitest`, `React Testing Library` | **100% Tests Passing** (`admin`: 10/10, `client`: 7/7 suites) validating UI states, auth routing, and global stores. | [React Specs](frontend-admin/README.md#-unit-testing)               |


## 📂 Project Structure

```plaintext
fund-marketplace/
├── backend-java-service/           # Java Spring Cloud Microservices
│   ├── backend-gateway/            # API Gateway
│   ├── backend-user-service/       # User & Auth Service
│   ├── backend-order-service/      # Order Processing
│   ├── backend-product-service/    # Product Manage
│   ├── backend-mcp-service/        # Mcp Service
│   └── ...
├── backend-ai-agent-service/       # Python AI Agent (LangGraph + RAG)
├── backend-customer-support-service/ # Python Customer Support (WebSocket)
├── frontend-admin/                 # Admin Dashboard Frontend
├── frontend-client/                # User Client Frontend
├── config-repo/                    # Centralized Configuration (Spring Cloud Config)
└── docker-compose.yml              # Container Orchestration
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- JDK 21+ (for development)
- Python 3.11+ (for development)
- Node.js (for frontend)

### Run Local Development (Mac)
If you are running the heavy middleware (Databases, Kafka, Redis, etc.) on a remote Server and want to run the application services locally on your Mac for development, use the provided advanced local development script:

```bash
# Start all services sequentially with health checks
./start-local-mac.sh start all

# Check the running status of all local services
./start-local-mac.sh status

# Stop all local services
./start-local-mac.sh stop all

# Restart a specific service (e.g., gateway)
./start-local-mac.sh restart gateway
```

### Run with Docker Compose
Deploy the entire system (including middleware) using Docker Compose. If deploying to a remote machine, switch Docker context first (`docker context use <remote-context>`).

```bash
# 1. Build all service images (first time or after code changes)
docker compose build

# 2. Start all services in detached mode
docker compose up -d

# 3. Check status
docker compose ps

# 4. View logs
docker compose logs --tail 100 backend-gateway          # Last 100 lines
docker compose logs -f backend-gateway                  # Follow logs in real-time
docker compose logs -f backend-gateway frontend-client  # Follow multiple services
docker compose logs --since 10m backend-gateway         # Last 10 minutes only

# 5. Rebuild and restart specific services after code changes
docker compose build backend-ai-agent-service frontend-client
docker compose up -d backend-ai-agent-service frontend-client

# 6. Stop all services
docker compose down

# 7. Stop and remove all data (volumes)
docker compose down -v
```

### Access Points

| Service | Local Dev | Docker (Nginx) |
|---------|-----------|----------------|
| **Admin UI** | `http://localhost:3000` | `http://<host>:80` |
| **Client UI** | `http://localhost:3001` | `http://<host>:81` |
| **Gateway API** | `http://localhost:9999` | (via Nginx proxy `/api/`) |
| **Eureka Dashboard** | `http://localhost:8761` | `http://<host>:8761` |
| **AI Agent API Docs** | `http://localhost:8000/docs` | `http://<host>:8000/docs` |
| **Support API Docs** | `http://localhost:8002/docs` | `http://<host>:8002/docs` |

> **Note:** In Docker, the frontend is served by Nginx. Admin runs on port 80 and Client on port 81. All API requests are proxied through Nginx to the Gateway, so there is no need to expose the Gateway port directly. In local dev, Vite dev servers run on ports 3000/3001 with built-in proxy rules.

## 👤 About the Author

This project is a personal portfolio piece demonstrating full-stack development capabilities with **Java Spring Cloud**, **Python AI Agents**, and **React**.

## 📄 License

This project is for personal portfolio demonstration purposes.

---
<div align="center">
    <p>Copyright © 2026 Fund Marketplace. All rights reserved.</p>
</div>
