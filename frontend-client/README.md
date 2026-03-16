# Fund Marketplace Client (Mobile Trading App)

<div align="center">

[![React](https://img.shields.io/badge/React-19.0.0-blue)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5.4.10-green)](https://vitejs.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.5.3-blue)](https://www.typescriptlang.org/)
[![Ant Design Mobile](https://img.shields.io/badge/Ant%20Design%20Mobile-5.38.0-orange)](https://mobile.ant.design/)

</div>

## 📱 Project Overview

This is the mobile frontend application for the Fund Marketplace, built with **React + TypeScript + Vite**. It provides a user-friendly interface for investors to browse funds, manage their portfolio, and execute trades, optimized for mobile devices.

## 📸 Application Screens

<div align="center">
  <table>
    <tr>
      <td align="center"><strong>Market & Details</strong></td>
      <td align="center"><strong>Trading & Orders</strong></td>
      <td align="center"><strong>Portfolio & AI</strong></td>
    </tr>
    <tr>
      <td><img src="../docs/images/client-markets.png" width="200"/></td>
      <td><img src="../docs/images/client-buy-and-sell.png" width="200"/></td>
      <td><img src="../docs/images/client-portfolio.png" width="200"/></td>
    </tr>
    <tr>
      <td><img src="../docs/images/client-fund-history.png" width="200"/></td>
      <td><img src="../docs/images/client-orders.png" width="200"/></td>
      <td><img src="../docs/images/client-ai-agent.png" width="200"/></td>
    </tr>
  </table>
</div>

## 🛠️ Technology Stack

| Category | Technology | Description |
|------|------|------|
| **Framework** | React 19 | Latest React features and hooks |
| **Language** | TypeScript | Static typing for better code quality |
| **Build Tool** | Vite 5 | Next generation frontend tooling |
| **UI Library** | Ant Design Mobile | Configurable Mobile UI components |
| **State Management** | Zustand | Small, fast and scalable bearbones state-management |
| **Routing** | React Router 6 | Client-side routing |
| **HTTP Client** | Axios | Promise based HTTP client for REST API |
| **Charting** | ECharts | Interactive financial charts |

## 📂 Project Structure

```
frontend-client/
├── src/
│   ├── api/            # API integration modules
│   ├── assets/         # Static assets (images, icons)
│   ├── components/     # Reusable UI components
│   ├── layouts/        # Page layouts (MainLayout, etc.)
│   ├── pages/          # Application pages (Markets, Portfolio, etc.)
│   ├── router/         # Route definitions
│   ├── store/          # Global state management (Zustand)
│   ├── styles/         # Global styles and CSS variables
│   ├── types/          # TypeScript type definitions
│   ├── utils/          # Utility functions (request interceptors, etc.)
│   ├── App.tsx         # Root component
│   └── main.tsx        # Entry point
├── .env                # Environment variables
├── package.json        # Dependencies
└── vite.config.ts      # Vite configuration
```

## 🔐 Core Features

*   **User Authentication**: Secure login and registration with JWT support.
*   **Market Overview**: Browse available funds with real-time performance data.
*   **Fund Details**: View detailed fund information, including historical net value trends (interactive charts).
*   **Trading**: Buy and sell funds with a streamlined interface.
*   **Portfolio Management**: Track asset allocation, total equity, and profit/loss.
*   **Order History**: View status of past and pending orders.
*   **Responsive Design**: Optimized for mobile devices using Ant Design Mobile.

## 🚀 Quick Start

### Prerequisites
*   Node.js >= 16
*   npm or yarn

### Installation & Run

```bash
# 1. Install dependencies
npm install

# 2. Start development server (Default port 5173)
npm run dev

# 3. Build for production
npm run build

# 4. Preview production build
npm run preview
```

### Environment Configuration (.env)

Create a `.env` file in the root directory of this module:

```ini
VITE_API_BASE_URL=http://localhost:9999  # Backend API Address
```

## 🧪 Unit Testing

The frontend client utilizes **Vitest** combined with **React Testing Library** for rigorous unit and component integration testing. 

### Running Tests
To run the standard test suite:

```bash
npm run test
```

### Coverage Reports
The application is fully instrumented to collect branch, line, and function coverage metrics. We maintain a passing baseline testing UI components, Zustand stores, and routing guards.

- **`frontend-client`**: **100% Tests Passing** 🟢 (7/7 Suites).

To generate the coverage report:

```bash
npm run test:coverage
```

## 🎨 Styling

The project uses standard CSS with CSS variables for theming. Global styles are defined in `src/styles/variables.css`.

## 📄 License

This project is for personal portfolio demonstration purposes.

---
<div align="center">
    <p>Copyright © 2026 Fund Marketplace. All rights reserved.</p>
</div>
