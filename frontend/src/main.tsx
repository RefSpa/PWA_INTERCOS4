import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './index.css'

// Simplified main.tsx for debugging
console.log('🚀 Main.tsx loading...')

// Start MSW in development
async function enableMocking() {
  console.log('🔧 Checking environment:', process.env.NODE_ENV)
  
  if (process.env.NODE_ENV !== 'development') {
    console.log('❌ Not in development mode, skipping MSW')
    return
  }

  try {
    console.log('📦 Importing MSW worker...')
    const { worker } = await import('./mocks/browser')
    console.log('✅ MSW worker imported successfully')

    console.log('🎯 Starting MSW worker...')
    await worker.start({
      onUnhandledRequest: 'bypass',
    })
    console.log('✅ MSW worker started successfully')
  } catch (error) {
    console.error('❌ Failed to start MSW:', error)
    throw error
  }
}

enableMocking()
  .then(() => {
    console.log('🎉 MSW enabled, rendering React app...')
    ReactDOM.createRoot(document.getElementById('root')!).render(
      <React.StrictMode>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </React.StrictMode>
    )
    console.log('✅ React app rendered successfully')
  })
  .catch((error) => {
    console.error('❌ Fatal error during initialization:', error)
    
    // Render error fallback
    ReactDOM.createRoot(document.getElementById('root')!).render(
      <div style={{
        padding: '20px',
        fontFamily: 'system-ui, sans-serif',
        color: '#e11d48',
        backgroundColor: '#fef2f2',
        border: '1px solid #fecaca',
        borderRadius: '8px',
        margin: '20px'
      }}>
        <h1>🚨 Erreur d'initialisation</h1>
        <p>Une erreur est survenue lors du démarrage de l'application :</p>
        <pre style={{
          backgroundColor: '#fee2e2',
          padding: '10px',
          borderRadius: '4px',
          fontSize: '14px',
          overflow: 'auto'
        }}>
          {error.message || error.toString()}
        </pre>
        <p><strong>Vérifiez la console pour plus de détails.</strong></p>
      </div>
    )
  })