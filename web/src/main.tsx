import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import { wakeServer } from './api/health.ts'
import App from './App.tsx'

history.scrollRestoration = 'manual' // App.tsx decides where a screen starts.

wakeServer()
document.addEventListener('visibilitychange', wakeServer) // They came back.

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
