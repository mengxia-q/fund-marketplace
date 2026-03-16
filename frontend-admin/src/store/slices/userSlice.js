import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { getUserList, getUserByUsername, getAdminUserList } from '@api/user';

// Async thunk for getting user list
export const fetchUserList = createAsyncThunk(
  'users/fetchUserList',
  async (_, { rejectWithValue }) => {
    try {
      const response = await getUserList();
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for getting user by username
export const fetchUserByUsername = createAsyncThunk(
  'users/fetchUserByUsername',
  async (username, { rejectWithValue }) => {
    try {
      const response = await getUserByUsername(username);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for getting admin user list
export const fetchAdminUserList = createAsyncThunk(
  'users/fetchAdminUserList',
  async (_, { rejectWithValue }) => {
    try {
      const response = await getAdminUserList();
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

const userSlice = createSlice({
  name: 'users',
  initialState: {
    users: [],
    adminUsers: [],
    user: null,
    loading: false,
    error: null,
  },
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
    clearUser: (state) => {
      state.user = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch user list cases
      .addCase(fetchUserList.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchUserList.fulfilled, (state, action) => {
        state.loading = false;
        state.users = action.payload;
        state.error = null;
      })
      .addCase(fetchUserList.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Fetch admin user list cases
      .addCase(fetchAdminUserList.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchAdminUserList.fulfilled, (state, action) => {
        state.loading = false;
        state.adminUsers = action.payload;
        state.error = null;
      })
      .addCase(fetchAdminUserList.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Fetch user by username cases
      .addCase(fetchUserByUsername.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchUserByUsername.fulfilled, (state, action) => {
        state.loading = false;
        state.user = action.payload;
        state.error = null;
      })
      .addCase(fetchUserByUsername.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      });
  }
});

export const { clearError, clearUser } = userSlice.actions;

export default userSlice.reducer;