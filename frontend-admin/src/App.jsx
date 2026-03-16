import React from 'react';
import { Provider } from 'react-redux';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/es/locale/zh_CN';
import AppRouter from './AppRouter';
import { store } from './store';
import { setupInterceptors } from './utils/request';
import './App.css';

import { useTranslation } from 'react-i18next';
import enUS from 'antd/es/locale/en_US';

setupInterceptors(store);

function App() {
  const { i18n } = useTranslation();

  const getAntdLocale = () => {
    if (i18n.language === 'en-US' || i18n.language === 'en') {
      return enUS;
    }
    return zhCN;
  };

  return (
    <Provider store={store}>
      <ConfigProvider locale={getAntdLocale()}>
        <div className="App">
          <AppRouter />
        </div>
      </ConfigProvider>
    </Provider>
  );
}

export default App;