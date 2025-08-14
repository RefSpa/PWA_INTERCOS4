
import { useState } from 'react'
import { reconcile, submit, validate, isSubmitted, isValidated } from '@/api/mock'
import { useAuth } from '@/store/auth'

export default function Reconciliation(){
  const { entity, period } = useAuth()
  const [counterparty, setCounterparty] = useState('ENT_002')
  const [view, setView] = useState<'globale'|'comptable'|'detail'>('globale')
  const [result, setResult] = useState<any>(null)

  function run(){
    if (!entity) return
    setResult(reconcile(entity, counterparty, period))
  }
  const submittedA = entity? isSubmitted(entity, period): false
  const submittedB = isSubmitted(counterparty, period)
  const validatedA = entity? isValidated(entity, period): false

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <input className="border rounded px-2 py-1" value={counterparty} onChange={e=>setCounterparty(e.target.value)} />
        <button className="border px-3 py-2 rounded" onClick={run}>Comparer</button>
        {entity && <button className="border px-3 py-2 rounded" onClick={()=>submit(entity, period)}>Soumettre</button>}
        {entity && <button className="border px-3 py-2 rounded" onClick={()=>validate(entity, period)}>Valider</button>}
        <div className="text-sm text-gray-600 ml-auto">
          Visibilité croisée: {submittedA && submittedB ? 'Synthèses visibles' : 'En attente double soumission'}{validatedA? ' — Détail déverrouillé pour la contrepartie':''}
        </div>
      </div>
      <div className="flex gap-2">
        {['globale','comptable','detail'].map(v=>(
          <button key={v} className={`border px-3 py-2 rounded ${view===v? 'bg-gray-100':''}`} onClick={()=>setView(v as any)}>
            {v==='globale'?'Vue Globale': v==='comptable'?'Vue Comptable':'Vue Détaillée'}
          </button>
        ))}
      </div>
      {result && view==='globale' && (
        <div className="p-3 border rounded">
          <div className="font-medium mb-2">Écarts globaux</div>
          <div className="text-sm">Matches: {result.matches.length} — A non lettrées: {result.unmatchedA.length} — B non lettrées: {result.unmatchedB.length}</div>
        </div>
      )}
      {result && view==='detail' && (
        <div className="p-3 border rounded">
          <div className="font-medium mb-2">Propositions 1-1 (référence)</div>
          <table className="min-w-full text-sm">
            <thead><tr className="border-b"><th className="text-left py-2 pr-4">Réf A</th><th className="text-left py-2 pr-4">Réf B</th><th className="text-left py-2 pr-4">MAD A</th><th className="text-left py-2 pr-4">MAD B</th><th className="text-left py-2 pr-4">Action</th></tr></thead>
            <tbody>
              {result.matches.map((m:any, idx:number)=>(
                <tr key={idx} className="border-b">
                  <td className="py-2 pr-4">{m.a.reference}</td>
                  <td className="py-2 pr-4">{m.b.reference}</td>
                  <td className="py-2 pr-4">{m.a.montantMAD}</td>
                  <td className="py-2 pr-4">{m.b.montantMAD}</td>
                  <td className="py-2 pr-4"><button className="border px-2 py-1 rounded">Accepter</button> <button className="border px-2 py-1 rounded">Refuser</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {result && view==='comptable' && (
        <div className="p-3 border rounded">
          <div className="font-medium mb-2">Comptes avec écarts (démo)</div>
          <ul className="list-disc pl-6 text-sm">
            <li>701100 — Diff: 120 000 MAD</li>
            <li>401200 — Diff: 45 000 MAD</li>
          </ul>
        </div>
      )}
    </div>
  )
}
