import { configureStore } from '@reduxjs/toolkit';
import authReducer from './slices/authSlice';
import userReducer from './slices/userSlice';
import fundReducer from './slices/fundSlice';
import orderReducer from './slices/orderSlice';
import taskReducer from './slices/taskSlice';
import roleReducer from './slices/roleSlice';
import ragReducer from './slices/ragSlice';

export const store = configureStore({
  reducer: {
    auth: authReducer,
    users: userReducer,
    funds: fundReducer,
    orders: orderReducer,
    tasks: taskReducer,
    roles: roleReducer,
    rag: ragReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: ['auth/login/fulfilled', 'auth/logout/fulfilled'],
      },
    }),
});

export default store;