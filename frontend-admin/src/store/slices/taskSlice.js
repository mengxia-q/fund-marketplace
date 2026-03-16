import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { getTaskList, getTaskById, createTask, updateTask, deleteTask, pauseTask, resumeTask } from '@api/task.js';

// Async thunk for getting task list
export const fetchTaskList = createAsyncThunk(
  'tasks/fetchTaskList',
  async (_, { rejectWithValue }) => {
    try {
      const response = await getTaskList();
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for getting task by ID
export const fetchTaskById = createAsyncThunk(
  'tasks/fetchTaskById',
  async (id, { rejectWithValue }) => {
    try {
      const response = await getTaskById(id);
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for creating task
export const createTaskThunk = createAsyncThunk(
  'tasks/createTask',
  async (taskData, { rejectWithValue }) => {
    try {
      const response = await createTask(taskData);
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for updating task
export const updateTaskThunk = createAsyncThunk(
  'tasks/updateTask',
  async ({ id, taskData }, { rejectWithValue }) => {
    try {
      const response = await updateTask(id, taskData);
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for deleting task
export const deleteTaskThunk = createAsyncThunk(
  'tasks/deleteTask',
  async (id, { rejectWithValue }) => {
    try {
      const response = await deleteTask(id);
      return { id, message: response.message };
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for pausing task
export const pauseTaskThunk = createAsyncThunk(
  'tasks/pauseTask',
  async ({ id }, { rejectWithValue }) => {
    try {
      await pauseTask(id);
      return { id, status: 'PAUSED' };
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

// Async thunk for resuming task
export const resumeTaskThunk = createAsyncThunk(
  'tasks/resumeTask',
  async ({ id }, { rejectWithValue }) => {
    try {
      await resumeTask(id);
      return { id, status: 'ACTIVE' };
    } catch (error) {
      return rejectWithValue(error.response?.data?.message || error.message);
    }
  }
);

const taskSlice = createSlice({
  name: 'tasks',
  initialState: {
    tasks: [],
    task: null,
    loading: false,
    error: null,
  },
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
    clearTask: (state) => {
      state.task = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch task list cases
      .addCase(fetchTaskList.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchTaskList.fulfilled, (state, action) => {
        state.loading = false;
        state.tasks = action.payload;
        state.error = null;
      })
      .addCase(fetchTaskList.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Fetch task by ID cases
      .addCase(fetchTaskById.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchTaskById.fulfilled, (state, action) => {
        state.loading = false;
        state.task = action.payload;
        state.error = null;
      })
      .addCase(fetchTaskById.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Create task cases
      .addCase(createTaskThunk.fulfilled, (state, action) => {
        state.tasks.push(action.payload);
        state.error = null;
      })
      .addCase(createTaskThunk.rejected, (state, action) => {
        state.error = action.payload;
      })
      // Update task cases
      .addCase(updateTaskThunk.fulfilled, (state, action) => {
        const index = state.tasks.findIndex(task => task.id === action.payload.id);
        if (index !== -1) {
          state.tasks[index] = action.payload;
        }
        if (state.task && state.task.id === action.payload.id) {
          state.task = action.payload;
        }
        state.error = null;
      })
      .addCase(updateTaskThunk.rejected, (state, action) => {
        state.error = action.payload;
      })
      // Delete task cases
      .addCase(deleteTaskThunk.fulfilled, (state, action) => {
        state.tasks = state.tasks.filter(task => task.id !== action.payload.id);
        if (state.task && state.task.id === action.payload.id) {
          state.task = null;
        }
        state.error = null;
      })
      .addCase(deleteTaskThunk.rejected, (state, action) => {
        state.error = action.payload;
      })
      // Pause task cases
      .addCase(pauseTaskThunk.fulfilled, (state, action) => {
        const index = state.tasks.findIndex(task => task.id === action.payload.id);
        if (index !== -1) {
          state.tasks[index] = { ...state.tasks[index], status: action.payload.status };
        }
        if (state.task && state.task.id === action.payload.id) {
          state.task = { ...state.task, status: action.payload.status };
        }
        state.error = null;
      })
      .addCase(pauseTaskThunk.rejected, (state, action) => {
        state.error = action.payload;
      })
      // Resume task cases
      .addCase(resumeTaskThunk.fulfilled, (state, action) => {
        const index = state.tasks.findIndex(task => task.id === action.payload.id);
        if (index !== -1) {
          state.tasks[index] = { ...state.tasks[index], status: action.payload.status };
        }
        if (state.task && state.task.id === action.payload.id) {
          state.task = { ...state.task, status: action.payload.status };
        }
        state.error = null;
      })
      .addCase(resumeTaskThunk.rejected, (state, action) => {
        state.error = action.payload;
      });
  }
});

export const { clearError, clearTask } = taskSlice.actions;

export default taskSlice.reducer;