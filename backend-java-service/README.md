 # Java Backend Services

This directory contains the Spring Cloud microservices that power the Fund Marketplace's core trading logic, user management, and administration features.

## 🏗️ Services Overview

| Service Name | Port | Description |
|--------------|------|-------------|
| **backend-eureka-server** | 8761 | Service Discovery & Registry. |
| **backend-config-server** | 8888 | Centralized Configuration Server. |
| **backend-gateway** | 9999 | API Gateway (Entry point). |
| **backend-user-service** | 8083 | User authentication (JWT) and profile management. |
| **backend-product-service** | 8085 | Fund product catalog, net value history, and market index closes from FRED. |
| **backend-order-service** | 8084 | Order processing and transaction management. |
| **backend-asset-service** | 8082 | User asset calculation and portfolio management. |
| **backend-task-service** | 8081 | Quartz-based distributed task scheduler. |
| **backend-admin-service** | 8080 | Administrative API for dashboard management. |
| **backend-common** | - | Shared library (Entities, DTOs, Utils). |

## 🛠️ Technology Stack

- **Language**: Java 21
- **Framework**: Spring Boot 3.2.5
- **Microservices**: Spring Cloud 2023.0.1
  - **Discovery**: Netflix Eureka
  - **Config**: Spring Cloud Config
  - **Gateway**: Spring Cloud Gateway
  - **Communication**: OpenFeign
  - **Circuit Breaker**: Resilience4j
- **Database**:
  - **ORM**: MyBatis-Plus 3.5.5
  - **RDBMS**: MySQL 8.0
  - **Cache**: Redis
- **Messaging**: Apache Kafka (Spring Kafka)
- **Scheduling**: Quartz Scheduler
- **Build Tool**: Maven 3.9+

## 🚀 Getting Started

### Prerequisites
- **JDK 21** (Required)
- **Maven 3.9+**
- **Docker** (For dependencies like MySQL, Redis, Kafka)

### Build
Run the following command in this directory to build all services:

```bash
mvn clean install -DskipTests
```

### Run Locally (Manual)
To run services manually, start them in this specific order:

1. **Infrastructure**:
   - `backend-eureka-server`
   - `backend-config-server`

2. **Gateways**:
   - `backend-gateway`

3. **Core Services**:
   - `backend-user-service`
   - `backend-product-service`
   - ... (others can follow)

```bash
# Example: Running a service
cd backend-eureka-server
mvn spring-boot:run
```

### Configuration
Configurations are managed by `backend-config-server` and stored in the `config-repo/` directory (located in this directory).
- `application.yml`: Global defaults.
- `{service-name}-{profile}.yml`: Service specific overrides (e.g., `backend-user-service-dev.yml`).

## 🧪 Unit Testing & Coverage

This project maintains high standards for code quality and reliability using an extensive testing suite built on **JUnit 5** and **Mockito**. We enforce coverage metrics using **Jacoco**.

### Running Tests and Generating Reports
To execute the entirely mocked unit test suite and generate the Jacoco coverage report across all modules:

```bash
mvn clean test jacoco:report
```

*Note: The generated HTML coverage reports will be located at `{module-name}/target/site/jacoco/index.html`.*

### Current Coverage Metrics
The core business layers meticulously capture entity manipulations, cache behavior, and data boundaries. The current Service Layer code coverage stands at:

| Module Name | Domain | Coverage (Service Layer) |
|-------------|--------|--------------------------|
| `backend-order-service` | Orders & Trading | **100.00%** |
| `backend-product-service` | Product Catalog | **100.00%** |
| `backend-user-service` | Authentication | **100.00%** |
| `backend-asset-service` | Total Holdings | **86.27%** |
| `backend-admin-service` | Dashboard Mgmt | **70.50%** |
| `backend-task-service` | Schedulers | **70.00%** |

## 🔒 Authentication
Authentication is handled via JWT.
- **Public Endpoints**: Accessible via Gateway.
- **Protected Endpoints**: Require `Authorization: Bearer <token>` header.
- **Internal Communication**: Feign clients use internal interceptors or are secured via network level isolation.

### 🔑 Authentication Flow
1. **User Login**: User submits credentials to `/public/user/login` (User Service) or `/admin/user/login` (Admin Service).
2. **Token Issuance**: Server validates credentials and returns a pair of tokens: `Access Token` (short-lived) and `Refresh Token` (long-lived).
3. **Request Authorization**: Client includes `Authorization: Bearer <Access Token>` header in subsequent requests.
4. **Gateway Verification**: Spring Cloud Gateway intercepts requests, validates the JWT signature and expiration.
5. **Service Verification**: Downstream services (e.g., Order Service) verify the parsed user context/roles passed by Gateway.
6. **Token Refresh**: When Access Token expires, client calls `/public/user/refresh` with the Refresh Token to obtain a new Access Token.

## 🔌 API Endpoints

### 👤 User Service (Port: 8083)
Base Path: `/public/user`

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/register` | Register a new user | No |
| POST | `/login` | User login (returns JWT) | No |
| POST | `/refresh` | Refresh access token | No |
| GET | `/{username}` | Get user details | Yes |
| GET | `/list` | List all users | Yes |

### 🛒 Product Service (Port: 8085)

**Public Endpoints**

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/public/product/list` | List all fund products |
| GET | `/public/product/{id}` | Get product by ID |
| GET | `/public/product/code/{fundCode}` | Get product by Fund Code |
| GET | `/public/product/{fundCode}/history` | Get net value history |
| GET | `/public/market/indices` | Latest daily close of the S&P 500 and Nasdaq-100 with the change over one day, one month and year to date (FRED; market context only) |
| GET | `/public/market/indices/{code}` | One index (`SP500`, `NASDAQ100`, or a common name); 404 with the list of available indices otherwise |

**Admin Endpoints** (Requires `fund:edit` or `fund:view` authority)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/product/list` | List all products (Admin view) |
| POST | `/admin/product/add` | Add new product |
| PUT | `/admin/product/update` | Update existing product |
| PUT | `/admin/product/update-net-value` | Update specific product net value |
| POST | `/admin/product/history/save` | Manually save history record |

### 📦 Order Service (Port: 8084)

**Public Endpoints**

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/order/create` | Create a buy/sell order for the logged-in user (user from the token) |
| GET | `/order/{id}` | Get one of the logged-in user's orders by ID |
| GET | `/order/my` | Get all orders of the logged-in user |

**Admin Endpoints** (Requires `order:view` or `order:edit`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/order/all` | List all orders in system |
| PUT | `/admin/order/update-status/{id}` | Update order status |

### 💰 Asset Service (Port: 8082)
Base Path: `/asset` (requires a user access token; the user is taken from the token)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/holdings` | The logged-in user's current holdings and PnL |
| GET | `/total` | The logged-in user's total asset summary |

Internal (service-to-service, not routed by the gateway; requires the `X-Internal-Token` header):

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/internal/asset/holdings/{userId}` | Holdings for a user, called by the MCP server on behalf of the authenticated chat user |

### 🛡️ Admin Service (Port: 8080)

**User Management** (Base: `/admin/user`)

| Method | Endpoint | Description | Auth Authority |
|--------|----------|-------------|----------------|
| GET | `/me` | Get current logged-in admin info | `isAuthenticated()` |
| GET | `/admin-list` | List all admin users | `user:view` |
| GET | `/customer-list` | List all customer users (CRM) | `user:view` |
| POST | `/create` | Create new admin user | `user:edit` |
| PUT | `/update/{id}` | Update admin user | `user:edit` |
| DELETE | `/delete/{id}` | Delete admin user | `user:edit` |
| POST | `/{id}/roles` | Assign roles to user | `user:edit` |

**Role Management** (Base: `/admin/role`)

| Method | Endpoint | Description | Auth Authority |
|--------|----------|-------------|----------------|
| GET | `/list` | List all roles | `system:view` |
| POST | `/create` | Create new role | `system:edit` |
| PUT | `/update/{id}` | Update role | `system:edit` |
| DELETE | `/delete/{id}` | Delete role | `system:edit` |
| GET | `/{id}/permissions` | Get permissions for a role | `system:view` |
| POST | `/{id}/permissions` | Assign permissions to role | `system:edit` |

**Task Management UI** (Base: `/admin/tasks`)

| Method | Endpoint | Description | Auth Authority |
|--------|----------|-------------|----------------|
| GET | `/` | List all scheduled tasks | `task:view` |
| GET | `/{id}` | Get task details | `task:view` |
| POST | `/` | Create new task | `task:edit` |
| PUT | `/{id}` | Update task | `task:edit` |
| DELETE | `/{id}` | Delete task | `task:edit` |
| POST | `/{id}/pause` | Pause task | `task:edit` |
| POST | `/{id}/resume` | Resume task | `task:edit` |

**CRM** (Base: `/admin/crm`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/user/{username}` | Get user details by username |

### ⚡ Task Service (Port: 8081)
Base Path: `/api/tasks`

Called by the Admin Service only, to control the Quartz scheduler. Every request needs the internal service
token (`X-Internal-Token`), because a job can publish to any Kafka topic.

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/schedule` | Schedule a new job dynamically |
| POST | `/pause/{group}/{name}` | Pause a running job |
| POST | `/resume/{group}/{name}` | Resume a paused job |
| DELETE | `/{group}/{name}` | Delete a job |

### 🤖 MCP Service (Port: 8089)

This service implements the **Model Context Protocol (MCP)**, allowing AI agents to call backend tools safely. It does not expose standard REST endpoints for humans but uses the MCP protocol.

**Registered Tools**

| Tool Name | Description | Parameters |
|-----------|-------------|------------|
| `getUserAssets` | Get user's asset holdings and balance. | `userId` (String, required) |
| `getFundList` | Get list of all available funds. | None |
| `getFundDetail` | Get detailed info about a specific fund. | `fundCode` (String, required) |
| `getIndexLevel` | Latest daily close and recent change of a market index (FRED), as context. Unsupported indices return "no data" and the list of available ones. | `indexCode` (String, required) |

**Transport**
- **Type**: SSE (Server-Sent Events) over WebFlux
- **Endpoint**: `/mcp/message` (Default Spring AI MCP endpoint)

## ⏰ Scheduled Tasks

System uses Quartz + Kafka for distributed task scheduling:

| Task Name | Group | Cron | Execution Time | Kafka Topic | Description |
|-----------|-------|------|----------------|-------------|-------------|
| `update-user-assets` | `asset-tasks` | `0 0 1 * * ?` | 1:00 AM | `TASK_TRIGGER_UPDATE_USER_ASSETS` | Update user asset holdings |
| `update-fund-net-values` | `product-tasks` | `0 0 0 * * ?` | 00:00 AM | `TASK_TRIGGER_UPDATE_NET_VALUE` | Update fund net values |
| `calculate-daily-sales` | `order-tasks` | `0 10 0 * * ?` | 00:10 AM | `TASK_TRIGGER_SALES_STATS` | Calculate daily sales stats |
| `update-market-indices` | `product-tasks` | `0 0 14 ? * TUE-SAT` | 14:00 UTC, Tue-Sat | `TASK_TRIGGER_UPDATE_MARKET_INDEX` | Load new S&P 500 and Nasdaq-100 closes from FRED (needs `FRED_API_KEY`; also runs at startup) |

### Execution Flow
```mermaid
graph LR
    A[Quartz Scheduler] -->|Trigger| B(Kafka Message)
    B -->|Consume| C[Consumer Service]
    C -->|Execute| D[Business Logic]
    D -->|Persist| E[Database]
```

## 🗄️ Database Schema (MySQL)

**Note**: This is a simplified overview. For the full DDL and column definitions, please refer to the [SQL Script](../sql-script/mysql/01-schema.sql).

### Core Tables

| Table Name | Description | Key Columns |
|------------|-------------|-------------|
| `user` | Stores customer information. | `id`, `username` |
| `fund_product` | Catalog of fund products. | `id`, `code`, `net_value` |
| `fund_order` | Records buy/sell transactions. | `id`, `user_id`, `status` |
| `user_asset` | Current holdings and PnL for users. | `user_id`, `fund_code` |
| `fund_net_value_history` | Historical NAV data for charts. | `fund_code`, `value_date` |
| `scheduled_task` | Dynamic configuration for Quartz jobs. | `job_name`, `cron_expression` |
| `admin_user` / `roles` | RBAC for Admin Dashboard. | `username`, `role_key` |

## 📄 License

[MIT](../LICENSE)
