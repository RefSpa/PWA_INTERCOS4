
import { useAuth } from '@/store/auth'
import dayjs from 'dayjs'

function Stat({label, value}:{label:string,value:string|number}){
  return <div className="p-4 rounded border">
    <div className="text-sm text-gray-600">{label}</div>
    <div className="text-2xl font-semibold">{value}</div>
  </div>
}

export default function Dashboard(){
  const { role, period } = useAuth()
  return (
    <div className="space-y-4">
      <div className="text-sm text-gray-600">
        Vue {role??'invité'} — Période: {period} — Cut-off: {dayjs(period+'-01').endOf('month').format('YYYY-MM-DD')}
      </div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <Stat label="Taux de lettrage" value="78%" />
        <Stat label="Écarts non justifiés" value="12" />
        <Stat label="Âge moyen des écarts" value="34 j" />
        <Stat label="Déverrouillages" value="2" />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <div className="p-4 border rounded">
          <div className="font-medium mb-2">Synthèse par entité / contrepartie</div>
          <ul className="text-sm list-disc pl-6 space-y-1">
            <li>ENT_001 ↔ ENT_002 — Écart 120 000 MAD — Statut: En cours</li>
            <li>ENT_001 ↔ ENT_003 — Écart 0 MAD — Statut: Réconcilié</li>
            <li>ENT_002 ↔ ENT_004 — Écart 45 000 MAD — Statut: Ouvert</li>
          </ul>
        </div>
        <div className="p-4 border rounded">
          <div className="font-medium mb-2">Alertes & jalons</div>
          <ul className="text-sm list-disc pl-6 space-y-1">
            <li>Approche cut-off dans 5 jours</li>
            <li>3 écarts dépassant seuil critique</li>
            <li>Relances envoyées: 7 (24-48h)</li>
          </ul>
        </div>
      </div>
    </div>
  )
}
