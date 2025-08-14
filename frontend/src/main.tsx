import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './index.css'

// Production-ready MSW integration
console.log('🚀 INTERCOS PWA loading...')

// Initialize React app
function renderApp() {
  ReactDOM.createRoot(document.getElementById('root')!).render(
    <React.StrictMode>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </React.StrictMode>
  )
  console.log('✅ INTERCOS PWA ready!')
}

// Enable MSW conditionally
async function enableMocking() {
  // Only run MSW in development when specifically enabled
  if (process.env.NODE_ENV === 'development' && window.location.search.includes('msw=true')) {
    console.log('🔧 Activating MSW for API simulation...')
    
    try {
      const { worker } = await import('./mocks/browser')
      await worker.start({
        onUnhandledRequest: 'bypass',
        quiet: true
      })
      console.log('✅ MSW activated successfully')
    } catch (error) {
      console.warn('⚠️ MSW failed to start:', error)
      console.log('🔄 Continuing without MSW...')
    }
  }
}

// Start the application
enableMocking().then(renderApp).catch((error) => {
  console.error('❌ Critical error:', error)
  renderApp() // Render app anyway
})

// PWA installation prompt
let deferredPrompt: any

window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault()
  deferredPrompt = e
  
  // Show install notification after 5 seconds
  setTimeout(() => {
    if (deferredPrompt && !window.matchMedia('(display-mode: standalone)').matches) {
      const installBanner = document.createElement('div')
      installBanner.innerHTML = `
        <div id="pwa-install" style="
          position: fixed; top: 20px; right: 20px; z-index: 9999;
          background: linear-gradient(135deg, #3b82f6, #8b5cf6);
          color: white; padding: 16px 20px; border-radius: 12px;
          box-shadow: 0 8px 32px rgba(0,0,0,0.2);
          font-family: system-ui, sans-serif; font-size: 14px;
          cursor: pointer; display: flex; align-items: center; gap: 12px;
          max-width: 320px; animation: slideIn 0.5s ease-out;
        ">
          <span style="font-size: 20px;">📱</span>
          <div>
            <div style="font-weight: 600; margin-bottom: 4px;">Installer INTERCOS</div>
            <div style="opacity: 0.9; font-size: 12px;">Application PWA disponible</div>
          </div>
          <button onclick="this.parentElement.parentElement.remove()" style="
            background: rgba(255,255,255,0.2); border: none; color: white;
            width: 24px; height: 24px; border-radius: 50%; cursor: pointer;
            font-size: 16px; display: flex; align-items: center; justify-content: center;
          ">×</button>
        </div>
      `
      
      installBanner.onclick = async () => {
        if (deferredPrompt) {
          deferredPrompt.prompt()
          const { outcome } = await deferredPrompt.userChoice
          if (outcome === 'accepted') {
            console.log('🎉 PWA installation accepted')
          }
          deferredPrompt = null
          installBanner.remove()
        }
      }
      
      document.body.appendChild(installBanner)
      
      // Auto-hide after 15 seconds
      setTimeout(() => {
        if (document.getElementById('pwa-install')) {
          installBanner.remove()
        }
      }, 15000)
    }
  }, 5000)
})

// Add slide-in animation
const style = document.createElement('style')
style.textContent = `
  @keyframes slideIn {
    from { transform: translateX(100%); opacity: 0; }
    to { transform: translateX(0); opacity: 1; }
  }
`
document.head.appendChild(style)