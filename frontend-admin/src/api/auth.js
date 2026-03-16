import axios from 'axios';
import api from '../utils/request'; // For authenticated requests

// Create a separate axios instance for auth requests that don't require access token
const authApi = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Auth API - JWT dual token implementation
export const login = async (credentials) => {
  const response = await authApi.post('/admin/user/login', credentials);
  return response.data;
};

export const refreshToken = async (refreshToken) => {
  const response = await authApi.post('/admin/user/refresh', { refreshToken });
  return response.data;
};

export const logout = async () => {
  // Clear all authentication data
  localStorage.removeItem('accessToken');
  localStorage.removeItem('refreshToken');
  localStorage.removeItem('user');

  return { success: true };
};