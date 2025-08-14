import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './index.css'

// Global MSW ready flag
declare global {
  interface Window {
    __MSW_READY__?: boolean
  }
}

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
      
      // Import MSW with specific config to avoid PWA conflicts
      const { worker } = await import('./mocks/browser')
      
      await worker.start({
        onUnhandledRequest: 'bypass',
        quiet: false,
        serviceWorker: {
          url: '/mockServiceWorker.js' // Use existing MSW service worker
        }
      })
      
      console.log('✅ MSW started successfully - API calls will be intercepted')
      console.log('📋 Available API endpoints:')
      console.log('  - GET /api/rows')
      console.log('  - POST /api/rows') 
      console.log('  - DELETE /api/rows/:id')
      console.log('  - POST /api/submit')
      console.log('  - POST /api/validate')
      console.log('  - POST /api/reconcile')
      console.log('  - GET /api/dashboard/stats')
      console.log('  - POST /api/import ← This endpoint is now active!')
      console.log('  - GET /api/audit')
      
      // Set global flag for MSW readiness
      window.__MSW_READY__ = true
      
      // Show MSW activation notification
      const notification = document.createElement('div')
      notification.innerHTML = `
        <div id="msw-notification" style="
          position: fixed; bottom: 20px; left: 20px; z-index: 9999;
          background: linear-gradient(135deg, #10b981, #059669);
          color: white; padding: 12px 16px; border-radius: 8px;
          box-shadow: 0 4px 12px rgba(0,0,0,0.15);
          font-family: system-ui, sans-serif; font-size: 14px;
          display: flex; align-items: center; gap: 8px;
          animation: slideInLeft 0.5s ease-out;
        ">
          <span>🟢</span>
          <span><strong>MSW ACTIVÉ</strong> - /api/import prêt!</span>
        </div>
      `
      
      document.body.appendChild(notification)
      
      // Auto-hide after 5 seconds  
      setTimeout(() => {
        if (document.getElementById('msw-notification')) {
          notification.remove()
        }
      }, 5000)
      
    } catch (error) {
      console.error('❌ MSW startup failed:', error)
      window.__MSW_READY__ = false
      
      // Show detailed error notification
      const errorNotification = document.createElement('div')
      errorNotification.innerHTML = `
        <div style="
          position: fixed; bottom: 20px; left: 20px; z-index: 9999;
          background: #ef4444; color: white; padding: 12px 16px; border-radius: 8px;
          font-family: system-ui, sans-serif; font-size: 14px; max-width: 400px;
        ">
          ❌ MSW failed to start<br>
          <small>/api/import will return 404 errors</small><br>
          <small>Error: ${error.message || 'Unknown error'}</small>
        </div>
      `
      
      document.body.appendChild(errorNotification)
      setTimeout(() => errorNotification.remove(), 8000)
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

// Add animations
const style = document.createElement('style')
style.textContent = `
  @keyframes slideInLeft {
    from { transform: translateX(-100%); opacity: 0; }
    to { transform: translateX(0); opacity: 1; }
  }
`
document.head.appendChild(style)