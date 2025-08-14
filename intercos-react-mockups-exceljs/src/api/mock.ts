
import dayjs from 'dayjs'

export type ImportRow = {
  id: string
  entite: string
  contrepartie: string
  periode: string
  reference: string
  nature: string
  compteLocal: string
  compteGroupe?: string
  date: string
  devise: string
  taux: number
  montantLocal: number
  montantMAD: number
  commentaire?: string
}

// In-memory store
const db: { rows: ImportRow[]; submissions: Record<string, {submittedAt: string, validated: boolean}> } = {
  rows: [],
  submissions: {},
}

export function seed() {
  if (db.rows.length) return
  const nowP = dayjs().format('YYYY-MM')
  for (let i=1;i<=20;i++){
    db.rows.push({
      id: String(i),
      entite: 'ENT_001',
      contrepartie: i%2? 'ENT_002':'ENT_003',
      periode: nowP,
      reference: `FAC-${1000+i}`,
      nature: i%3? 'VENTE':'AVOIR',
      compteLocal: i%2? '701100':'401200',
      compteGroupe: 'INT-REV',
      date: dayjs().subtract(i, 'day').format('YYYY-MM-DD'),
      devise: i%2? 'EUR':'USD',
      taux: i%2? 10.8: 10.0,
      montantLocal: i*1000,
      montantMAD: Math.round(i*1000*(i%2?10.8:10.0)),
      commentaire: i%4? '': 'A vérifier'
    })
  }
}

export function getRows(periode?: string, entite?: string){
  return db.rows.filter(r => (periode? r.periode===periode : true) && (entite? r.entite===entite : true))
}

export function upsertRow(row: ImportRow){
  const idx = db.rows.findIndex(r=>r.id===row.id)
  if (idx>=0) db.rows[idx]=row; else db.rows.push(row)
}

export function deleteRow(id: string){
  const idx = db.rows.findIndex(r=>r.id===id)
  if (idx>=0) db.rows.splice(idx,1)
}

export function submit(entity: string, period: string){
  const key = `${entity}:${period}`
  db.submissions[key] = { submittedAt: new Date().toISOString(), validated: false }
  return db.submissions[key]
}

export function validate(entity: string, period: string){
  const key = `${entity}:${period}`
  if (db.submissions[key]) db.submissions[key].validated = true
}

export function isSubmitted(entity: string, period: string){
  return !!db.submissions[`${entity}:${period}`]
}

export function isValidated(entity: string, period: string){
  const s = db.submissions[`${entity}:${period}`]
  return !!(s && s.validated)
}

// naive reconciliation suggestions: 1-1 by reference equality across entities
export function reconcile(entityA: string, entityB: string, period: string){
  const a = db.rows.filter(r=>r.entite===entityA && r.periode===period)
  const b = db.rows.filter(r=>r.entite===entityB && r.periode===period)
  const matches: {a: ImportRow, b: ImportRow}[] = []
  const unmatchedA: ImportRow[] = []
  const unmatchedB = b.slice()
  for (const ra of a){
    const idx = unmatchedB.findIndex(rb => rb.reference===ra.reference && Math.abs(rb.montantMAD - ra.montantMAD)<=1)
    if (idx>=0){
      matches.push({a: ra, b: unmatchedB[idx]})
      unmatchedB.splice(idx,1)
    } else {
      unmatchedA.push(ra)
    }
  }
  return { matches, unmatchedA, unmatchedB }
}
