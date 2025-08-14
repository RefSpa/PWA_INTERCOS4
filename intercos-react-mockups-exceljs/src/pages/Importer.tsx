
import { useEffect, useMemo, useRef, useState } from 'react'
import Papa from 'papaparse'
import ExcelJS from 'exceljs'
import { getRows, upsertRow, deleteRow, ImportRow } from '@/api/mock'
import { useAuth } from '@/store/auth'

type Err = { line: number, field: string, message: string }

export default function Importer(){
  const { period, entity } = useAuth()
  const [rows, setRows] = useState<ImportRow[]>([])
  const [errors, setErrors] = useState<Err[]>([])
  const fileRef = useRef<HTMLInputElement>(null)

  useEffect(()=>{ setRows(getRows(period, entity ?? undefined)) }, [period, entity])

  function validate(r: ImportRow): Err[]{
    const errs: Err[] = []
    if (!r.reference) errs.push({ line: Number(r.id), field: 'reference', message: 'Référence obligatoire'})
    if (!/^\d{4}-\d{2}-\d{2}$/.test(r.date)) errs.push({ line: Number(r.id), field: 'date', message: 'Date au format AAAA-MM-JJ'})
    if (!/^[A-Z]{3}$/.test(r.devise)) errs.push({ line: Number(r.id), field: 'devise', message: 'Devise ISO 4217'})
    if (Math.abs(r.montantMAD - r.montantLocal*r.taux) > 1) errs.push({ line: Number(r.id), field: 'montantMAD', message: 'Cohérence montant/taux/MAD'})
    return errs
  }

  function onFile(file: File){
    const ext = file.name.split('.').pop()?.toLowerCase()
    if (ext === 'csv'){
      Papa.parse(file, { header: true, complete: res => {
        const imported = (res.data as any[]).map((r,i)=> ({
          id: String(Date.now()+i),
          entite: entity ?? 'ENT_001',
          contrepartie: r.contrepartie || 'ENT_002',
          periode: period,
          reference: r.reference || '',
          nature: r.nature || '',
          compteLocal: r.compteLocal || '',
          compteGroupe: r.compteGroupe || '',
          date: r.date || '',
          devise: r.devise || 'MAD',
          taux: Number(r.taux || 1),
          montantLocal: Number(r.montantLocal || 0),
          montantMAD: Number(r.montantMAD || 0),
          commentaire: r.commentaire || ''
        }))
        const allErrs = imported.flatMap(validate)
        setErrors(allErrs)
        imported.forEach(upsertRow)
        setRows(getRows(period, entity ?? undefined))
      }})
    } else {
      const reader = new FileReader()
      reader.onload = () => {
        const wb = XLSX.read(reader.result, { type: 'binary' })
        const ws = wb.Sheets[wb.SheetNames[0]]
        const data = XLSX.utils.sheet_to_json(ws)
        const imported = (data as any[]).map((r,i)=> ({
          id: String(Date.now()+i),
          entite: entity ?? 'ENT_001',
          contrepartie: r.contrepartie || 'ENT_002',
          periode: period,
          reference: r.reference || '',
          nature: r.nature || '',
          compteLocal: r.compteLocal || '',
          compteGroupe: r.compteGroupe || '',
          date: r.date || '',
          devise: r.devise || 'MAD',
          taux: Number(r.taux || 1),
          montantLocal: Number(r.montantLocal || 0),
          montantMAD: Number(r.montantMAD || 0),
          commentaire: r.commentaire || ''
        }))
        const allErrs = imported.flatMap(validate)
        setErrors(allErrs)
        imported.forEach(upsertRow)
        setRows(getRows(period, entity ?? undefined))
      }
      reader.readAsBinaryString(file)
    }
  }

  const totals = useMemo(()=>{
    return rows.reduce((acc,r)=>{ acc.mad += r.montantMAD; acc.local += r.montantLocal; return acc }, {mad:0, local:0})
  }, [rows])

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        <input ref={fileRef} type="file" accept=".csv,.xlsx" onChange={e=> e.target.files && onFile(e.target.files[0])} />
        <button className="border px-3 py-2 rounded" onClick={()=>fileRef.current?.click()}>Importer CSV/XLSX</button>
        <a className="border px-3 py-2 rounded" href="https://sheet.new" target="_blank">Télécharger gabarit (exemple)</a>
      </div>
      {errors.length>0 && (
        <div className="border rounded p-3 bg-red-50">
          <div className="font-medium mb-2">Erreurs détectées</div>
          <ul className="text-sm list-disc pl-6 space-y-1">
            {errors.slice(0,10).map((e,i)=> <li key={i}>Ligne {e.line}: {e.field} — {e.message}</li>)}
          </ul>
          {errors.length>10 && <div className="text-xs text-gray-500 mt-1">+{errors.length-10} autres…</div>}
        </div>
      )}
      <div className="text-sm text-gray-600">Total lignes: {rows.length} — Somme MAD: {totals.mad.toLocaleString()}</div>
      <div className="overflow-auto">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="text-left border-b">
              {['Ref','Entité','Contrepartie','Date','Devise','Taux','Montant','MAD','Commentaire',''].map(h=>(
                <th key={h} className="py-2 pr-6">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(r=> (
              <tr key={r.id} className="border-b">
                <td className="py-2 pr-6">{r.reference}</td>
                <td className="py-2 pr-6">{r.entite}</td>
                <td className="py-2 pr-6">{r.contrepartie}</td>
                <td className="py-2 pr-6">{r.date}</td>
                <td className="py-2 pr-6">{r.devise}</td>
                <td className="py-2 pr-6">{r.taux}</td>
                <td className="py-2 pr-6">{r.montantLocal}</td>
                <td className="py-2 pr-6">{r.montantMAD}</td>
                <td className="py-2 pr-6">{r.commentaire}</td>
                <td><button className="text-red-600" onClick={()=>{ deleteRow(r.id); location.reload() }}>Supprimer</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
