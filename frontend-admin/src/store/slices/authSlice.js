import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { login as apiLogin, refreshToken as apiRefreshToken, logout as apiLogout } from '@api/auth';

// Async thunk for login - now uses JWT
export const loginUser = createAsyncThunk(
  'auth/login',
  async ({ username, password }, { rejectWithValue }) => {
    try {
      const response = await apiLogin({ username, password });

      // Store tokens in localStorage
      if (response.accessToken) {
        localStorage.setItem('accessToken', response.accessToken);
        localStorage.setItem('refreshToken', response.refreshToken);

        // Login response already contains complete user info with roles and permissions
        const userInfo = response.user;

        // Store user info
        localStorage.setItem('user', JSON.stringify(userInfo));

        return {
          accessToken: response.accessToken,
          refreshToken: response.refreshToken,
          user: userInfo,
          expiresIn: response.expiresIn
        };
      } else {
        return rejectWithValue('No access token received');
      }
    } catch (error) {
      console.error('Error in login:', error);
      return rejectWithValue(error.response?.data?.message || error.message || 'Login failed');
    }
  }
);

// Async thunk for refreshing token
export const refreshAccessToken = createAsyncThunk(
  'auth/refreshAccessToken',
  async (_, { rejectWithValue, getState }) => {
    try {
      const state = getState();
      const refreshToken = state.auth.refreshToken || localStorage.getItem('refreshToken');

      if (!refreshToken) {
        return rejectWithValue('No refresh token available');
      }

      const response = await apiRefreshToken(refreshToken);

      if (response.accessToken) {
        localStorage.setItem('accessToken', response.accessToken);
        return {
          accessToken: response.accessToken,
          refreshToken: response.refreshToken,
        };
      } else {
        return rejectWithValue('No new access token received');
      }
    } catch (error) {
      console.error('Error refreshing token:', error);
      return rejectWithValue(error.response?.data?.message || error.message || 'Token refresh failed');
    }
  }
);

// Async thunk for logout
export const logoutUser = createAsyncThunk(
  'auth/logout',
  async (_, { rejectWithValue }) => {
    try {
      const response = await apiLogout();
      if (response.success) {
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
        localStorage.removeItem('user');
        return response;
      } else {
        return rejectWithValue(response.message);
      }
    } catch (error) {
      return rejectWithValue(error.message || error.response?.data?.message);
    }
  }
);

const authSlice = createSlice({
  name: 'auth',
  initialState: {
    user: localStorage.getItem('user') ? JSON.parse(localStorage.getItem('user')) : null,
    accessToken: localStorage.getItem('accessToken'),
    refreshToken: localStorage.getItem('refreshToken'),
    loading: false,
    error: null,
    isAuthenticated: !!(localStorage.getItem('accessToken')),
    isRefreshing: false,
  },
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
    setAuthState: (state, action) => {
      state.user = action.payload.user;
      state.accessToken = action.payload.accessToken;
      state.refreshToken = action.payload.refreshToken;
      state.isAuthenticated = true;
      state.loading = false;
    },
    resetAuth: (state) => {
      state.user = null;
      state.accessToken = null;
      state.refreshToken = null;
      state.isAuthenticated = false;
      state.loading = false;
      state.error = null;
      state.isRefreshing = false;
    }
  },
  extraReducers: (builder) => {
    builder
      // Login cases
      .addCase(loginUser.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(loginUser.fulfilled, (state, action) => {
        state.loading = false;
        state.user = action.payload.user;
        state.accessToken = action.payload.accessToken;
        state.refreshToken = action.payload.refreshToken;
        state.isAuthenticated = true;
        state.error = null;
      })
      .addCase(loginUser.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
        state.isAuthenticated = false;
      })
      // Token refresh cases
      .addCase(refreshAccessToken.pending, (state) => {
        state.isRefreshing = true;
        state.error = null;
      })
      .addCase(refreshAccessToken.fulfilled, (state, action) => {
        state.isRefreshing = false;
        state.accessToken = action.payload.accessToken;
        // refreshToken might be the same or updated depending on implementation
        if (action.payload.refreshToken) {
          state.refreshToken = action.payload.refreshToken;
          localStorage.setItem('refreshToken', action.payload.refreshToken);
        }
        state.error = null;
      })
      .addCase(refreshAccessToken.rejected, (state, action) => {
        state.isRefreshing = false;
        state.error = action.payload;
        state.isAuthenticated = false;
        state.accessToken = null;
        state.refreshToken = null;
        state.user = null;
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
        localStorage.removeItem('user');
      })
      // Logout cases
      .addCase(logoutUser.fulfilled, (state) => {
        state.user = null;
        state.accessToken = null;
        state.refreshToken = null;
        state.isAuthenticated = false;
        state.error = null;
        state.loading = false;
        state.isRefreshing = false;
      })
      .addCase(logoutUser.rejected, (state, action) => {
        state.error = action.payload;
      });
  }
});

export const { clearError, setAuthState, resetAuth } = authSlice.actions;

export default authSlice.reducer;