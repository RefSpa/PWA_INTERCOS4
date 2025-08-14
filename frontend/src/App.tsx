import { Route, Routes, Navigate } from 'react-router-dom'
import { useEffect } from 'react'
import { Toaster } from 'sonner'

// Pages
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Importer from './pages/Importer'
import Reconciliation from './pages/Reconciliation'
import Audit from './pages/Audit'

// Layout
import Page from './components/layout/Page'

// Store
import { useAuth } from './store/auth'

export default function App() {
  const { role } = useAuth()

  // Redirect to login if not authenticated
  if (!role) {
    return (
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    )
  }

  return (
    <>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/login" element={<Login />} />
        <Route 
          path="/dashboard" 
          element={
            <Page title="Tableau de bord" subtitle="Vue d'ensemble des réconciliations">
              <Dashboard />
            </Page>
          } 
        />
        <Route 
          path="/import" 
          element={
            <Page title="Import & Saisie" subtitle="Importation et gestion des données">
              <Importer />
            </Page>
          } 
        />
        <Route 
          path="/reconciliation" 
          element={
            <Page title="Réconciliation" subtitle="Processus de réconciliation bilatérale">
              <Reconciliation />
            </Page>
          } 
        />
        <Route 
          path="/audit" 
          element={
            <Page title="Piste d'audit" subtitle="Traçabilité et historique des actions">
              <Audit />
            </Page>
          } 
        />
      </Routes>
      
      {/* Global Toast Notifications */}
      <Toaster 
        position="top-right"
        richColors
        closeButton
        expand={false}
        duration={5000}
      />
    </>
  )
}