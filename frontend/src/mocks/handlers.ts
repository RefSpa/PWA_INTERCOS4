import { http, HttpResponse } from 'msw'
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
  status: 'brouillon' | 'soumise' | 'reconciliation' | 'prete' | 'definitif' | 'gel'
  submittedAt?: string
  validatedAt?: string
}

export type ReconciliationMatch = {
  a: ImportRow
  b: ImportRow
  status: 'pending' | 'accepted' | 'rejected'
  comment?: string
}

export type Submission = {
  entityPeriod: string
  submittedAt: string
  validated: boolean
  status: ImportRow['status']
}

// In-memory store
const store = {
  rows: [] as ImportRow[],
  submissions: {} as Record<string, Submission>,
  reconciliations: [] as ReconciliationMatch[],
  auditLog: [] as Array<{
    id: string
    userId: string
    action: string
    entityId: string
    timestamp: string
    details: any
  }>
}

// Seed data
function seedData() {
  if (store.rows.length > 0) return
  
  const nowP = dayjs().format('YYYY-MM')
  for (let i = 1; i <= 30; i++) {
    store.rows.push({
      id: String(i),
      entite: i <= 15 ? 'ENT_001' : 'ENT_002',
      contrepartie: i <= 15 ? 'ENT_002' : 'ENT_001',
      periode: nowP,
      reference: `FAC-${1000 + i}`,
      nature: i % 3 ? 'VENTE' : 'ACHAT',
      compteLocal: i % 2 ? '701100' : '401200',
      compteGroupe: 'INT-REV',
      date: dayjs().subtract(i, 'day').format('YYYY-MM-DD'),
      devise: i % 2 ? 'EUR' : 'USD',
      taux: i % 2 ? 10.8 : 10.0,
      montantLocal: i * 1000,
      montantMAD: Math.round(i * 1000 * (i % 2 ? 10.8 : 10.0)),
      commentaire: i % 4 ? '' : 'À vérifier',
      status: i <= 10 ? 'brouillon' : i <= 20 ? 'soumise' : 'reconciliation'
    })
  }
}

// Initialize seed data
seedData()

export const handlers = [
  // Get rows with filters
  http.get('/api/rows', ({ request }) => {
    const url = new URL(request.url)
    const periode = url.searchParams.get('periode')
    const entite = url.searchParams.get('entite')
    const status = url.searchParams.get('status')
    
    let filteredRows = store.rows
    
    if (periode) {
      filteredRows = filteredRows.filter(r => r.periode === periode)
    }
    if (entite) {
      filteredRows = filteredRows.filter(r => r.entite === entite)
    }
    if (status) {
      filteredRows = filteredRows.filter(r => r.status === status)
    }
    
    return HttpResponse.json({
      data: filteredRows,
      meta: {
        total: filteredRows.length,
        page: 1,
        limit: 50
      }
    })
  }),

  // Create or update row
  http.post('/api/rows', async ({ request }) => {
    const row = await request.json() as ImportRow
    
    const existingIndex = store.rows.findIndex(r => r.id === row.id)
    if (existingIndex >= 0) {
      store.rows[existingIndex] = { ...row, status: row.status || 'brouillon' }
    } else {
      store.rows.push({ ...row, id: String(Date.now()), status: 'brouillon' })
    }
    
    // Add to audit log
    store.auditLog.push({
      id: String(Date.now()),
      userId: 'user123',
      action: existingIndex >= 0 ? 'UPDATE_ROW' : 'CREATE_ROW',
      entityId: row.entite,
      timestamp: new Date().toISOString(),
      details: row
    })
    
    return HttpResponse.json({ success: true, data: row })
  }),

  // Delete row
  http.delete('/api/rows/:id', ({ params }) => {
    const { id } = params
    const index = store.rows.findIndex(r => r.id === id)
    
    if (index >= 0) {
      const deletedRow = store.rows.splice(index, 1)[0]
      
      // Add to audit log
      store.auditLog.push({
        id: String(Date.now()),
        userId: 'user123',
        action: 'DELETE_ROW',
        entityId: deletedRow.entite,
        timestamp: new Date().toISOString(),
        details: { id, reference: deletedRow.reference }
      })
      
      return HttpResponse.json({ success: true })
    }
    
    return HttpResponse.json({ error: 'Row not found' }, { status: 404 })
  }),

  // Submit declaration
  http.post('/api/submit', async ({ request }) => {
    const { entity, period } = await request.json() as { entity: string, period: string }
    const key = `${entity}:${period}`
    
    // Update rows status
    store.rows.forEach(row => {
      if (row.entite === entity && row.periode === period && row.status === 'brouillon') {
        row.status = 'soumise'
        row.submittedAt = new Date().toISOString()
      }
    })
    
    store.submissions[key] = { 
      entityPeriod: key,
      submittedAt: new Date().toISOString(), 
      validated: false,
      status: 'soumise'
    }
    
    // Add to audit log
    store.auditLog.push({
      id: String(Date.now()),
      userId: 'user123',
      action: 'SUBMIT_DECLARATION',
      entityId: entity,
      timestamp: new Date().toISOString(),
      details: { entity, period }
    })
    
    return HttpResponse.json({ success: true, data: store.submissions[key] })
  }),

  // Validate declaration
  http.post('/api/validate', async ({ request }) => {
    const { entity, period } = await request.json() as { entity: string, period: string }
    const key = `${entity}:${period}`
    
    if (store.submissions[key]) {
      store.submissions[key].validated = true
      store.submissions[key].status = 'reconciliation'
      
      // Update rows status
      store.rows.forEach(row => {
        if (row.entite === entity && row.periode === period && row.status === 'soumise') {
          row.status = 'reconciliation'
          row.validatedAt = new Date().toISOString()
        }
      })
      
      // Add to audit log  
      store.auditLog.push({
        id: String(Date.now()),
        userId: 'user123',
        action: 'VALIDATE_DECLARATION',
        entityId: entity,
        timestamp: new Date().toISOString(),
        details: { entity, period }
      })
    }
    
    return HttpResponse.json({ success: true, data: store.submissions[key] })
  }),

  // Get submission status
  http.get('/api/submissions/:entity/:period', ({ params }) => {
    const { entity, period } = params
    const key = `${entity}:${period}`
    const submission = store.submissions[key]
    
    return HttpResponse.json({
      submitted: !!submission,
      validated: submission?.validated || false,
      status: submission?.status || 'brouillon'
    })
  }),

  // Reconciliation
  http.post('/api/reconcile', async ({ request }) => {
    const { entityA, entityB, period } = await request.json() as { 
      entityA: string, entityB: string, period: string 
    }
    
    const rowsA = store.rows.filter(r => r.entite === entityA && r.periode === period)
    const rowsB = store.rows.filter(r => r.entite === entityB && r.periode === period)
    
    const matches: ReconciliationMatch[] = []
    const unmatchedA: ImportRow[] = []
    const unmatchedB = rowsB.slice()
    
    for (const ra of rowsA) {
      const idx = unmatchedB.findIndex(rb => 
        rb.reference === ra.reference && 
        Math.abs(rb.montantMAD - ra.montantMAD) <= 100
      )
      
      if (idx >= 0) {
        matches.push({
          a: ra,
          b: unmatchedB[idx],
          status: 'pending'
        })
        unmatchedB.splice(idx, 1)
      } else {
        unmatchedA.push(ra)
      }
    }
    
    // Add to audit log
    store.auditLog.push({
      id: String(Date.now()),
      userId: 'user123',
      action: 'RECONCILE',
      entityId: entityA,
      timestamp: new Date().toISOString(),
      details: { entityA, entityB, period, matches: matches.length }
    })
    
    return HttpResponse.json({
      matches,
      unmatchedA,
      unmatchedB,
      summary: {
        totalA: rowsA.length,
        totalB: rowsB.length,
        matched: matches.length,
        unmatchedA: unmatchedA.length,
        unmatchedB: unmatchedB.length
      }
    })
  }),

  // Dashboard stats
  http.get('/api/dashboard/stats', ({ request }) => {
    const url = new URL(request.url)
    const entity = url.searchParams.get('entity')
    const period = url.searchParams.get('period')
    
    let filteredRows = store.rows
    if (entity) filteredRows = filteredRows.filter(r => r.entite === entity)
    if (period) filteredRows = filteredRows.filter(r => r.periode === period)
    
    const totalAmount = filteredRows.reduce((sum, row) => sum + row.montantMAD, 0)
    const reconciliationRate = Math.round((filteredRows.filter(r => r.status === 'reconciliation').length / filteredRows.length) * 100)
    const pendingDiscrepancies = filteredRows.filter(r => r.status === 'soumise').length
    
    return HttpResponse.json({
      reconciliationRate: reconciliationRate + '%',
      pendingDiscrepancies,
      averageAge: '24 j',
      unlocks: 2,
      totalAmount,
      totalRows: filteredRows.length
    })
  }),

  // Audit log
  http.get('/api/audit', ({ request }) => {
    const url = new URL(request.url)
    const entity = url.searchParams.get('entity')
    const page = parseInt(url.searchParams.get('page') || '1')
    const limit = parseInt(url.searchParams.get('limit') || '20')
    
    let filteredLogs = store.auditLog
    if (entity) {
      filteredLogs = filteredLogs.filter(log => log.entityId === entity)
    }
    
    const startIndex = (page - 1) * limit
    const paginatedLogs = filteredLogs.slice(startIndex, startIndex + limit)
    
    return HttpResponse.json({
      data: paginatedLogs,
      meta: {
        total: filteredLogs.length,
        page,
        limit,
        totalPages: Math.ceil(filteredLogs.length / limit)
      }
    })
  }),

  // File upload simulation
  http.post('/api/import', async ({ request }) => {
    const formData = await request.formData()
    const file = formData.get('file') as File
    
    // Simulate file processing
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    const mockImportedRows: ImportRow[] = [
      {
        id: String(Date.now()),
        entite: 'ENT_001',
        contrepartie: 'ENT_002',
        periode: dayjs().format('YYYY-MM'),
        reference: 'IMP-001',
        nature: 'VENTE',
        compteLocal: '701100',
        compteGroupe: 'INT-REV',
        date: dayjs().format('YYYY-MM-DD'),
        devise: 'EUR',
        taux: 10.8,
        montantLocal: 5000,
        montantMAD: 54000,
        status: 'brouillon'
      }
    ]
    
    // Add imported rows to store
    store.rows.push(...mockImportedRows)
    
    return HttpResponse.json({
      success: true,
      imported: mockImportedRows.length,
      errors: [],
      data: mockImportedRows
    })
  })
]