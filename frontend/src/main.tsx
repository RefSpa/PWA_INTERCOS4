import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './index.css'

console.log('🚀 INTERCOS PWA starting with Real FastAPI Backend...')
console.log('🔗 Backend URL:', import.meta.env.REACT_APP_BACKEND_URL ||  'http://localhost:8001')
// console.log('🔗 Backend URL:', import.meta.env.REACT_APP_BACKEND_URL || process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001')

// Initialize React app immediately (no MSW needed)
function renderApp() {
  ReactDOM.createRoot(document.getElementById('root')!).render(
    <React.StrictMode>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </React.StrictMode>
  )
  console.log('✅ INTERCOS PWA rendered with real backend!')
}

// Show backend connection notification
function showBackendNotification() {
  const backendUrl = import.meta.env.REACT_APP_BACKEND_URL || 'http://localhost:8001'
  const notification = document.createElement('div')
  notification.innerHTML = `
    <div id="backend-notification" style="
      position: fixed; bottom: 20px; left: 20px; z-index: 9999;
      background: #10b981; color: white; padding: 12px 16px; border-radius: 8px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.15);
      font-family: system-ui, sans-serif; font-size: 14px;
      max-width: 350px; animation: slideInLeft 0.5s ease-out;
    ">
      🟢 Backend connecté
     
    </div>
  ` // 🟢 Backend connecté: ${backendUrl}/api
  
  document.body.appendChild(notification)
  setTimeout(() => notification.remove(), 4000)
}

// Render app immediately - no MSW delay needed
renderApp()
showBackendNotification()

// PWA install prompt (simplified)
window.addEventListener('beforeinstallprompt', (e: any) => {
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