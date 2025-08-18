import { ImportRow } from '@/mocks/handlers'

// Use the backend URL from environment variable
const BACKEND_URL = import.meta.env.REACT_APP_BACKEND_URL|| 'http://localhost:8001'
const API_BASE = `${BACKEND_URL}/api`

console.log('🔗 API Base URL:', API_BASE)

// API client configuration
const apiClient = {
  get: async (url: string) => {
    const fullUrl = `${API_BASE}${url}`

    console.log('📡 GET:', fullUrl)
    const response = await fetch(fullUrl)
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    return response.json()
  },
  
  post: async (url: string, data?: any) => {
    const fullUrl = `${API_BASE}${url}`
    console.log('📡 POST:', fullUrl, data)
    const response = await fetch(fullUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: data ? JSON.stringify(data) : undefined
    })
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    return response.json()
  },
  
  delete: async (url: string) => {
    const fullUrl = `${API_BASE}${url}`
    console.log('📡 DELETE:', fullUrl)
    const response = await fetch(fullUrl, { method: 'DELETE' })
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    return response.json()
  },
  
  upload: async (url: string, formData: FormData) => {
    const fullUrl = `${API_BASE}${url}`
    console.log(`📤 Uploading to: ${fullUrl}`)
    
    const response = await fetch(fullUrl, {
      method: 'POST',
      body: formData
    })
    
    console.log(`📥 Upload response status: ${response.status}`)
    
    if (!response.ok) {
      const errorText = await response.text()
      console.error(`❌ Upload failed: ${response.status} - ${errorText}`)
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    const result = await response.json()
    console.log('✅ Upload successful:', result)
    return result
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
  
  import: (file: File, entity: string = 'DISLOG', period: string = '2024-01') => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('entity', entity)
    formData.append('period', period)
    return apiClient.upload('/import', formData)
  }
}

export const authApi = {
  login: (username: string, password: string, entity?: string) => 
    apiClient.post('/auth/login', { username, password, entity }),
    
  logout: () => apiClient.post('/auth/logout')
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

// export const dashboardApi = {
//   getStats: (entity?: string, period?: string) => {
//     const params = new URLSearchParams()
//     if (entity) params.append('entity', entity)
//     if (period) params.append('period', period)
    
//     return apiClient.get(`/dashboard/stats?${params.toString()}`)
//   }
// }

export const dashboardApi = {
  getStats: (entity?: string, period?: string) => {
    const params = new URLSearchParams()
    if (entity) params.append('entity', entity)
    if (period) params.append('period', period)
    
    return apiClient.get(`/dashboard/stats?${params.toString()}`)
  },

  getEntitySummaries: (period?: string) => {
    const params = new URLSearchParams()
    if (period) params.append('period', period)
    
    return apiClient.get(`/dashboard/entity-summaries?${params.toString()}`)
  },

  getAlerts: (entity?: string) => {
    const params = new URLSearchParams()
    if (entity) params.append('entity', entity)
    
    return apiClient.get(`/dashboard/alerts?${params.toString()}`)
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