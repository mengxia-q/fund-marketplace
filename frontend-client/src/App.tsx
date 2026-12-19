import { Suspense } from 'react'
import { RouterProvider } from 'react-router-dom'
import { ConfigProvider, App as AntApp, Spin } from 'antd'
import enUS from 'antd/locale/en_US'
import router from './router'
import { theme } from './styles/theme'

function App() {
  return (
    <ConfigProvider locale={enUS} theme={theme}>
      <AntApp>
        <Suspense fallback={<div style={{ display: 'grid', placeItems: 'center', height: '60vh' }}><Spin /></div>}>
          <RouterProvider router={router} />
        </Suspense>
      </AntApp>
    </ConfigProvider>
  )
}

export default App
