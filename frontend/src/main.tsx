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

// Start MSW with timeout and fallback
async function startMSW() {
  if (process.env.NODE_ENV === 'development') {
    const timeoutPromise = new Promise((_, reject) =>
      setTimeout(() => reject(new Error('MSW timeout after 3 seconds')), 3000)
    )
    
    try {
      console.log('🔧 Starting MSW with 3s timeout...')
      
      const mswPromise = (async () => {
        const { worker } = await import('./mocks/browser')
        await worker.start({
          onUnhandledRequest: 'bypass',
          quiet: false,
          serviceWorker: {
            url: '/mockServiceWorker.js'
          }
        })
        return worker
      })()
      
      await Promise.race([mswPromise, timeoutPromise])
      
      console.log('✅ MSW started successfully!')
      window.__MSW_READY__ = true
      
      // Show success notification
      showMSWNotification('🟢 MSW ACTIF - /api/import disponible!', '#10b981')
      
    } catch (error) {
      console.error('❌ MSW failed:', error.message)
      window.__MSW_READY__ = false
      
      // Show fallback notification
      showMSWNotification(`⚠️ MSW indisponible - ${error.message}`, '#f59e0b')
      
      // Enable fallback mode for import
      enableFallbackMode()
    }
  }
}

function showMSWNotification(message: string, color: string) {
  const notification = document.createElement('div')
  notification.innerHTML = `
    <div id="msw-notification" style="
      position: fixed; bottom: 20px; left: 20px; z-index: 9999;
      background: ${color}; color: white; padding: 12px 16px; border-radius: 8px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.15);
      font-family: system-ui, sans-serif; font-size: 14px;
      max-width: 350px; animation: slideInLeft 0.5s ease-out;
    ">
      ${message}
    </div>
  `
  
  document.body.appendChild(notification)
  setTimeout(() => notification.remove(), 5000)
}

function enableFallbackMode() {
  // Patch fetch to handle /api/import locally without MSW
  const originalFetch = window.fetch
  
  window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url
    
    // Handle /api/import with local fallback
    if (url.includes('/api/import') && init?.method === 'POST') {
      console.log('🔧 Fallback mode: handling /api/import locally')
      
      // Simulate processing delay
      await new Promise(resolve => setTimeout(resolve, 1000))
      
      // Return mock response
      return new Response(JSON.stringify({
        success: true,
        imported: 1,
        errors: [],
        data: [{
          id: String(Date.now()),
          entite: 'ENT_001',
          contrepartie: 'ENT_002',
          periode: new Date().toISOString().slice(0, 7),
          reference: 'FALLBACK-001',
          nature: 'VENTE',
          compteLocal: '701100',
          date: new Date().toISOString().slice(0, 10),
          devise: 'EUR',
          taux: 10.8,
          montantLocal: 1000,
          montantMAD: 10800,
          status: 'brouillon'
        }]
      }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' }
      })
    }
    
    // For other API calls, return 404 with helpful message
    if (url.includes('/api/')) {
      return new Response(JSON.stringify({
        error: 'MSW non disponible',
        message: 'Utilisation des données de démonstration',
        fallback: true
      }), {
        status: 200, // Return 200 to avoid errors
        headers: { 'Content-Type': 'application/json' }
      })
    }
    
    // Use original fetch for non-API requests
    return originalFetch(input, init)
  }
  
  console.log('🔧 Fallback mode enabled for API calls')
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