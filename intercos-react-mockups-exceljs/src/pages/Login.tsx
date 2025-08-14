
import { useAuth, Role } from '@/store/auth'
import { useNavigate } from 'react-router-dom'
import { useState } from 'react'

export default function Login(){
  const { loginAs } = useAuth()
  const nav = useNavigate()
  const [entity, setEntity] = useState('ENT_001')

  function doLogin(role: Role){
    loginAs(role, role==='filiale'? entity : undefined)
    nav('/dashboard')
  }

  return (
    <div className="min-h-screen grid place-items-center bg-gray-50">
      <div className="bg-white p-6 rounded-lg shadow w-full max-w-md">
        <h1 className="text-lg font-semibold mb-4">Connexion</h1>
        <div className="space-y-3">
          <div className="text-sm text-gray-700">Se connecter en tant que :</div>
          <div className="flex gap-2 flex-wrap">
            <button className="border px-3 py-2 rounded" onClick={()=>doLogin('filiale')}>Filiale</button>
            <button className="border px-3 py-2 rounded" onClick={()=>doLogin('siege')}>Siège</button>
            <button className="border px-3 py-2 rounded" onClick={()=>doLogin('direction')}>Direction</button>
          </div>
          <div className="mt-4">
            <label className="text-sm block mb-1">Code filiale (si profil Filiale)</label>
            <input className="border rounded w-full px-2 py-1" value={entity} onChange={e=>setEntity(e.target.value)} />
          </div>
        </div>
      </div>
    </div>
  )
}
