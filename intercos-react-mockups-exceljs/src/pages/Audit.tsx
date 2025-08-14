
export default function Audit(){
  return (
    <div className="space-y-3">
      <div className="text-sm text-gray-600">Journal d'audit (démo) — Qui/Quoi/Quand/Pourquoi</div>
      <ul className="text-sm list-disc pl-6">
        <li>2025-08-10 10:12 — ENT_001 a soumis la période 2025-08</li>
        <li>2025-08-10 10:13 — ENT_002 a soumis la période 2025-08</li>
        <li>2025-08-11 08:30 — ENT_001 a validé sa déclaration</li>
        <li>2025-08-11 09:00 — Réconciliation ENT_001 ↔ ENT_002</li>
      </ul>
    </div>
  )
}
