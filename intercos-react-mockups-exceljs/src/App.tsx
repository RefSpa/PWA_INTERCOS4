
import { Route, Routes, Navigate } from 'react-router-dom'
import Page from './components/Page'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Importer from './pages/Importer'
import Reconciliation from './pages/Reconciliation'
import Audit from './pages/Audit'
import { useEffect } from 'react'
import { seed } from './api/mock'

export default function App(){
  useEffect(()=>{ seed() }, [])
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="/login" element={<Login />} />
      <Route path="/dashboard" element={<Page title="Tableaux de bord"><Dashboard /></Page>} />
      <Route path="/import" element={<Page title="Import & Saisie"><Importer /></Page>} />
      <Route path="/reconciliation" element={<Page title="Réconciliation"><Reconciliation /></Page>} />
      <Route path="/audit" element={<Page title="Piste d'audit"><Audit /></Page>} />
    </Routes>
  )
}
