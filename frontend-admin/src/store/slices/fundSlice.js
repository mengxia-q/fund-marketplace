import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { getFundList, getFundById, addFund, updateFund, updateFundNetValue } from '@api/fund';

// Async thunk for getting fund list
export const fetchFundList = createAsyncThunk(
  'funds/fetchFundList',
  async (_, { rejectWithValue }) => {
    try {
      const response = await getFundList();
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for getting fund by ID
export const fetchFundById = createAsyncThunk(
  'funds/fetchFundById',
  async (id, { rejectWithValue }) => {
    try {
      const response = await getFundById(id);
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for adding fund
export const createFund = createAsyncThunk(
  'funds/createFund',
  async (fundData, { rejectWithValue }) => {
    try {
      const response = await addFund(fundData);
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for updating fund
export const modifyFund = createAsyncThunk(
  'funds/modifyFund',
  async ({ id, fundData }, { rejectWithValue }) => {
    try {
      const response = await updateFund({ id, ...fundData });
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for updating fund net value
export const modifyFundNetValue = createAsyncThunk(
  'funds/modifyFundNetValue',
  async ({ fundCode, netValue }, { rejectWithValue }) => {
    try {
      const response = await updateFundNetValue({ fundCode, netValue });
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

const fundSlice = createSlice({
  name: 'funds',
  initialState: {
    funds: [],
    fund: null,
    loading: false,
    error: null,
  },
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
    clearFund: (state) => {
      state.fund = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch fund list cases
      .addCase(fetchFundList.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchFundList.fulfilled, (state, action) => {
        state.loading = false;
        state.funds = action.payload;
        state.error = null;
      })
      .addCase(fetchFundList.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Fetch fund by ID cases
      .addCase(fetchFundById.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchFundById.fulfilled, (state, action) => {
        state.loading = false;
        state.fund = action.payload;
        state.error = null;
      })
      .addCase(fetchFundById.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Create fund cases
      .addCase(createFund.fulfilled, (state, action) => {
        state.funds.push(action.payload);
        state.error = null;
      })
      .addCase(createFund.rejected, (state, action) => {
        state.error = action.payload;
      })
      // Modify fund cases
      .addCase(modifyFund.fulfilled, (state, action) => {
        const index = state.funds.findIndex(fund => fund.id === action.payload.id);
        if (index !== -1) {
          state.funds[index] = action.payload;
        }
        if (state.fund && state.fund.id === action.payload.id) {
          state.fund = action.payload;
        }
        state.error = null;
      })
      .addCase(modifyFund.rejected, (state, action) => {
        state.error = action.payload;
      })
      // Modify fund net value cases
      .addCase(modifyFundNetValue.fulfilled, (state, action) => {
        const index = state.funds.findIndex(fund => fund.code === action.payload.code);
        if (index !== -1) {
          state.funds[index] = action.payload;
        }
        if (state.fund && state.fund.code === action.payload.code) {
          state.fund = action.payload;
        }
        state.error = null;
      })
      .addCase(modifyFundNetValue.rejected, (state, action) => {
        state.error = action.payload;
      });
  }
});

export const { clearError, clearFund } = fundSlice.actions;

export default fundSlice.reducer;