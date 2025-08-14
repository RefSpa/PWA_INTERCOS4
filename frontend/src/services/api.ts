import { ImportRow } from '@/mocks/handlers'

const API_BASE = '/api'

// API client configuration
const apiClient = {
  get: async (url: string) => {
    const response = await fetch(`${API_BASE}${url}`)
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    return response.json()
  },
  
  post: async (url: string, data?: any) => {
    const response = await fetch(`${API_BASE}${url}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: data ? JSON.stringify(data) : undefined
    })
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    return response.json()
  },
  
  delete: async (url: string) => {
    const response = await fetch(`${API_BASE}${url}`, { method: 'DELETE' })
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    return response.json()
  },
  
  upload: async (url: string, formData: FormData) => {
    const response = await fetch(`${API_BASE}${url}`, {
      method: 'POST',
      body: formData
    })
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    return response.json()
  }
}

// API functions
export const rowsApi = {
  getAll: (filters?: { periode?: string; entite?: string; status?: string }) => {
    const params = new URLSearchParams()
    if (filters?.periode) params.append('periode', filters.periode)
    if (filters?.entite) params.append('entite', filters.entite)
    if (filters?.status) params.append('status', filters.status)
    
    return apiClient.get(`/rows?${params.toString()}`)
  },
  
  create: (row: Partial<ImportRow>) => apiClient.post('/rows', row),
  update: (row: ImportRow) => apiClient.post('/rows', row),
  delete: (id: string) => apiClient.delete(`/rows/${id}`),
  
  import: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return apiClient.upload('/import', formData)
  }
}

export const submissionsApi = {
  submit: (entity: string, period: string) => 
    apiClient.post('/submit', { entity, period }),
  
  validate: (entity: string, period: string) => 
    apiClient.post('/validate', { entity, period }),
  
  getStatus: (entity: string, period: string) => 
    apiClient.get(`/submissions/${entity}/${period}`)
}

export const reconciliationApi = {
  reconcile: (entityA: string, entityB: string, period: string) =>
    apiClient.post('/reconcile', { entityA, entityB, period })
}

export const dashboardApi = {
  getStats: (entity?: string, period?: string) => {
    const params = new URLSearchParams()
    if (entity) params.append('entity', entity)
    if (period) params.append('period', period)
    
    return apiClient.get(`/dashboard/stats?${params.toString()}`)
  }
}

export const auditApi = {
  getLogs: (filters?: { entity?: string; page?: number; limit?: number }) => {
    const params = new URLSearchParams()
    if (filters?.entity) params.append('entity', filters.entity)
    if (filters?.page) params.append('page', filters.page.toString())
    if (filters?.limit) params.append('limit', filters.limit.toString())
    
    return apiClient.get(`/audit?${params.toString()}`)
  }
}