# Fund Marketplace Admin (Fund Marketplace Management Platform)

<div align="center">

[![React](https://img.shields.io/badge/React-18.3.1-blue)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5.4.10-green)](https://vitejs.dev/)
[![Ant Design](https://img.shields.io/badge/Ant%20Design-5.28.0-blueviolet)](https://ant.design/)
[![Redux Toolkit](https://img.shields.io/badge/Redux%20Toolkit-2.10.1-purple)](https://redux-toolkit.js.org/)

</div>

## 📋 Project Overview

Fund Marketplace Admin is a modern Single Page Application (SPA) built with **React + Vite + Ant Design**. It provides core management functionalities for the fund trading platform, utilizing a **RBAC (Role-Based Access Control)** permission model to ensure different administrator roles can perform business operations safely and efficiently.

## 📸 Management Portal

<div align="center">
  <table>
    <tr>
      <td align="center"><strong>Dashboard Overview</strong></td>
      <td align="center"><strong>RAG Knowledge Base</strong></td>
    </tr>
    <tr>
      <td><img src="../docs/images/admin-dashboard.png" width="400"/></td>
      <td><img src="../docs/images/admin-rag.png" width="400"/></td>
    </tr>
  </table>
</div>

## 🏗️ Technology Stack

| Category | Technology | Description |
|------|------|------|
| **Core Framework** | React 18 | Functional Components + Hooks |
| **Build Tool** | Vite 5 | Fast development and build experience |
| **UI Library** | Ant Design 5 | Enterprise-class UI design language |
| **State Management** | Redux Toolkit | Centralized state management (User, Fund, Order, Role) |
| **Router** | React Router 6 | Declarative routing and permission guards |
| **HTTP Client** | Axios | Interceptor encapsulation (Token auto-injection/refresh) |
| **Charts** | ECharts | Data visualization (Dashboard) |

## 📂 Project Structure

```
frontend-admin/
├── src/
│   ├── assets/          # Static assets
│   ├── components/      # Shared components
│   │   ├── Layout/      # Layout components (MainLayout, Header, Sider)
│   │   └── ...
│   ├── pages/           # Page components
│   │   ├── Dashboard/       # Dashboard
│   │   ├── UserManagement/  # User Management
│   │   ├── FundManagement/  # Fund Product Management
│   │   ├── OrderManagement/ # Order Management
│   │   ├── CustomerSupport/ # Customer Support
│   │   ├── System/          # System Management (Roles)
│   │   ├── TaskManagement/  # Scheduled Task Management
│   │   └── Login/           # Login Page
│   ├── store/           # Redux State Management
│   │   ├── slices/      # Redux Slices (auth, fund, order, user, role)
│   │   └── index.js     # Store Configuration
│   ├── utils/           # Utility functions
│   │   ├── request.js   # Axios wrapper (interceptors)
│   │   └── permissions.js # Permission check utilities
│   ├── App.jsx          # Root component
│   ├── AppRouter.jsx    # Router configuration and guard
│   └── main.jsx         # Entry point
├── .env                 # Environment variables
├── package.json         # Dependencies
└── vite.config.js       # Vite configuration
```

## 🔐 Core Features

### 1. Granular RBAC Permission Control
The system implements a permission control system based on menus and buttons:
*   **Menu Visibility**: Dynamically renders sidebar menus based on the user's `resource:view` permissions.
*   **Route Protection**: `PermissionRoute` component intercepts unauthorized access and redirects to 403 page.
*   **Operation Permission**: Button-level control (e.g., "Edit", "Delete"), relying on `resource:edit` permissions.

**Permission Identifier Examples**:
*   `user:view` / `user:edit` - User Management
*   `fund:view` / `fund:edit` - Fund Management
*   `order:view` / `order:edit` - Order Management
*   `support:view` / `support:edit` - Customer Support
*   `system:view` / `system:edit` - System/Role Management

### 2. Security Authentication Mechanism
*   **JWT Authentication**: Uses Access Token + Refresh Token mechanism.
*   **Auto Renewal**: Axios response interceptor automatically captures 401 errors and attempts to refresh the Token, achieving seamless renewal.
*   **Secure Logout**: Clears local storage and redirects to the login page.

### 3. Business Modules
*   **📊 Dashboard**: Real-time overview of system status.
*   **👥 User Management**: CRUD operations for admin accounts, role assignment.
*   **💰 Fund Management**: 
    *   Create, edit, list/delist fund products.
    *   Net value updates and historical record maintenance.
*   **📝 Order Management**: View user trading orders, process order status (Confirm/Cancel).
*   **🎧 Customer Support**:
    *   Real-time chat support, handling user inquiries.
    *   AI smart assistant aiding responses.
*   **⚙️ System Management**: 
    *   **Role Management**: Custom roles and their permission sets (e.g., "Product Manager" only has fund management permissions).
    *   **Task Management**: Monitor and control background scheduled tasks (e.g., net value updates, asset calculations).

## 🚀 Quick Start

### Prerequisites
*   Node.js >= 16
*   npm or yarn

### Installation & Run

```bash
# 1. Install dependencies
npm install

# 2. Start development server (Default port 3000)
npm run dev

# 3. Build for production
npm run build
```

### Environment Configuration (.env)

```ini
VITE_API_BASE_URL=http://localhost:9999  # Backend API Address
```

## 🧪 Unit Testing

The Admin portal utilizes **Vitest** combined with **React Testing Library** for rigorous unit and component integration testing, explicitly validating role-based rendering and Route protection guards. 

### Running Tests
To run the standard test suite:

```bash
npm run test
```

### Coverage Reports
The application is fully instrumented to collect branch, line, and function coverage metrics. We maintain a passing baseline testing UI components, Zustand stores, and routing guards.

- **`frontend-admin`**: **100% Tests Passing** 🟢 (10/10 Suites).

To generate the coverage report:

```bash
npm run test:coverage
```

## 📄 License

This project is for personal portfolio demonstration purposes.

---
<div align="center">
    <p>Copyright © 2026 Fund Marketplace. All rights reserved.</p>
</div>