import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useSelector } from 'react-redux';
import MainLayout from '@components/Layout/MainLayout';
import LoginPage from '@/pages/Login/LoginPage';
import CallbackPage from '@/pages/Callback/CallbackPage';
import DashboardPage from '@/pages/Dashboard/DashboardPage';
import UserManagementPage from '@/pages/UserManagement/UserManagementPage';
import FundManagementPage from '@/pages/FundManagement/FundManagementPage';
import OrderManagementPage from '@/pages/OrderManagement/OrderManagementPage';
import TaskManagementPage from '@/pages/TaskManagement/TaskManagementPage';
import SystemManagementPage from '@/pages/System/SystemManagementPage';
import CustomerSupportPage from '@/pages/CustomerSupport';
import RAGManagementPage from '@/pages/RAGManagement';
import NotFoundPage from '@/pages/NotFound/NotFoundPage';
import ForbiddenPage from '@/pages/Forbidden/ForbiddenPage';
import PermissionRoute from '@/components/PermissionRoute';

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const { isAuthenticated } = useSelector(state => state.auth);
  return isAuthenticated ? children : <Navigate to="/login" />;
};

// Public Route Component
const PublicRoute = ({ children }) => {
  const { isAuthenticated } = useSelector(state => state.auth);
  return !isAuthenticated ? children : <Navigate to="/" />;
};

const AppRouter = () => {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes for login and callback */}
        <Route
          path="/login"
          element={
            <PublicRoute>
              <LoginPage />
            </PublicRoute>
          }
        />
        <Route
          path="/callback"
          element={
            <PublicRoute>
              <CallbackPage />
            </PublicRoute>
          }
        />

        {/* 403 Forbidden route */}
        <Route path="/403" element={<ForbiddenPage />} />

        {/* Protected routes with layout and permission checks */}
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <MainLayout />
            </ProtectedRoute>
          }
        >
          {/* Dashboard - accessible to all authenticated users */}
          <Route index element={<DashboardPage />} />

          {/* User Management - requires user:view permission */}
          <Route
            path="users"
            element={
              <PermissionRoute requiredPermission="user:view">
                <UserManagementPage />
              </PermissionRoute>
            }
          />

          {/* Fund Management - requires fund:view permission */}
          <Route
            path="funds"
            element={
              <PermissionRoute requiredPermission="fund:view">
                <FundManagementPage />
              </PermissionRoute>
            }
          />

          {/* Order Management - requires order:view permission */}
          <Route
            path="orders"
            element={
              <PermissionRoute requiredPermission="order:view">
                <OrderManagementPage />
              </PermissionRoute>
            }
          />

          {/* Task Management - requires task:view permission */}
          <Route
            path="tasks"
            element={
              <PermissionRoute requiredPermission="task:view">
                <TaskManagementPage />
              </PermissionRoute>
            }
          />

          {/* System Management - requires system:view permission */}
          <Route
            path="system"
            element={
              <PermissionRoute requiredPermission="system:view">
                <SystemManagementPage />
              </PermissionRoute>
            }
          />

          {/* Customer Support */}
          <Route
            path="support"
            element={<CustomerSupportPage />}
          />

          {/* RAG Management - requires rag:view permission */}
          <Route
            path="rag/management"
            element={
              <PermissionRoute requiredPermission="rag:view">
                <RAGManagementPage />
              </PermissionRoute>
            }
          />
        </Route>

        {/* 404 route */}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  );
};

export default AppRouter;