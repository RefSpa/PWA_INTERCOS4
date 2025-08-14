import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './index.css'

console.log('🚀 INTERCOS PWA starting...')

// Initialize React app immediately
function renderApp() {
  ReactDOM.createRoot(document.getElementById('root')!).render(
    <React.StrictMode>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </React.StrictMode>
  )
  console.log('✅ INTERCOS PWA rendered successfully!')
}

// Start MSW after app renders (non-blocking)
async function startMSW() {
  if (process.env.NODE_ENV === 'development') {
    try {
      console.log('🔧 Starting MSW in background...')
      const { worker } = await import('./mocks/browser')
      await worker.start({
        onUnhandledRequest: 'bypass',
        quiet: false
      })
      console.log('✅ MSW started successfully - API calls will be intercepted')
    } catch (error) {
      console.warn('⚠️ MSW startup failed:', error)
    }
  }
}

// Render app immediately, start MSW in background
renderApp()
startMSW()

// PWA install prompt (simplified)
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault()
  
  setTimeout(() => {
    if (confirm('📱 Installer INTERCOS comme application native ?')) {
      e.prompt()
    }
  }, 10000) // Show after 10 seconds
})