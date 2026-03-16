import React from 'react';
import { render } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { BrowserRouter } from 'react-router-dom';

// Create a generic reducer for tests if auth slice is missing, but ideally we mock the real store structure
const defaultPreloadedState = {
  auth: {
    user: null,
    isAuthenticated: false,
    token: null,
    permissions: [],
    loading: false,
    error: null
  }
};

const rootReducer = (state = defaultPreloadedState, action) => {
  if (action.type === 'auth/setCredentials') {
    return { ...state, auth: { ...state.auth, ...action.payload } };
  }
  return state;
};

export function renderWithProviders(
  ui,
  {
    preloadedState = defaultPreloadedState,
    store = configureStore({ reducer: rootReducer, preloadedState }),
    route = '/',
    ...renderOptions
  } = {}
) {
  window.history.pushState({}, 'Test page', route);

  function Wrapper({ children }) {
    return (
      <Provider store={store}>
        <BrowserRouter>{children}</BrowserRouter>
      </Provider>
    );
  }

  return { store, ...render(ui, { wrapper: Wrapper, ...renderOptions }) };
}
