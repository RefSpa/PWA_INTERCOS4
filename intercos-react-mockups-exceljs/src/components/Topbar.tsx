
import { useAuth } from '@/store/auth'
import { Link } from 'react-router-dom'

export default function Topbar(){
  const { role, entity, period, setPeriod, logout } = useAuth()
  return (
    <div className="w-full border-b bg-white">
      <div className="max-w-7xl mx-auto px-4 py-3 flex items-center gap-4">
        <Link to="/" className="font-semibold">INTERCOS</Link>
        <nav className="flex gap-3 text-sm">
          <Link to="/dashboard">Dashboard</Link>
          <Link to="/import">Import & Saisie</Link>
          <Link to="/reconciliation">Réconciliation</Link>
          <Link to="/audit">Audit</Link>
        </nav>
        <div className="ml-auto flex items-center gap-3 text-sm">
          <input
            className="border rounded px-2 py-1"
            value={period}
            onChange={e=>setPeriod(e.target.value)}
            placeholder="AAAA-MM"
          />
          {role ? (
            <>
              <span className="text-gray-600">Profil: {role} {entity? `(${entity})`:''}</span>
              <button className="border px-2 py-1 rounded" onClick={logout}>Déconnexion</button>
            </>
          ) : (
            <Link to="/login" className="border px-2 py-1 rounded">Connexion</Link>
          )}
        </div>
      </div>
    </div>
  )
}
