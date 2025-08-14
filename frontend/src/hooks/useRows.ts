import { useState, useEffect } from 'react'
import { rowsApi, dashboardApi } from '@/services/api'
import { ImportRow } from '@/mocks/handlers'
import { useAuth } from '@/store/auth'

export function useRows(filters?: { periode?: string; entite?: string; status?: string }) {
  const [rows, setRows] = useState<ImportRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const { entity: userEntity, period: userPeriod } = useAuth()

  const fetchRows = async () => {
    try {
      setLoading(true)
      setError(null)
      
      // Use user's entity and period as defaults
      const effectiveFilters = {
        ...filters,
        entite: filters?.entite || userEntity || 'ENT_001',
        periode: filters?.periode || userPeriod || '2024-01'
      }
      
      console.log('🔍 Fetching rows with filters:', effectiveFilters)
      const response = await rowsApi.getAll(effectiveFilters)
      setRows(response.data || [])
      console.log(`✅ Loaded ${response.data?.length || 0} rows`)
    } catch (err) {
      console.error('❌ Rows API failed:', err)
      setError(err instanceof Error ? err.message : 'Erreur lors du chargement des données')
      setRows([]) // Use empty array on error
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchRows()
  }, [filters?.periode, filters?.entite, filters?.status, userEntity, userPeriod])

  const createRow = async (row: Partial<ImportRow>) => {
    try {
      await rowsApi.create(row)
      await fetchRows() // Refresh data
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur lors de la création')
      throw err
    }
  }

  const updateRow = async (row: ImportRow) => {
    try {
      await rowsApi.update(row)
      await fetchRows() // Refresh data
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur lors de la modification')
      throw err
    }
  }

  const deleteRow = async (id: string) => {
    try {
      await rowsApi.delete(id)
      await fetchRows() // Refresh data
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur lors de la suppression')
      throw err
    }
  }

  const importFile = async (file: File) => {
    try {
      setLoading(true)
      
      // Use user's entity and period for import
      const entity = userEntity || 'ENT_001'
      const period = userPeriod || '2024-01'
      
      console.log(`📤 Importing file for entity: ${entity}, period: ${period}`)
      const response = await rowsApi.import(file, entity, period)
      
      console.log('✅ Import successful:', response)
      await fetchRows() // Refresh data
      return response
    } catch (err) {
      console.error('❌ Import failed:', err)
      setError(err instanceof Error ? err.message : 'Erreur lors de l\'import')
      throw err
    } finally {
      setLoading(false)
    }
  }

  return {
    rows,
    loading,
    error,
    fetchRows,
    createRow,
    updateRow,
    deleteRow,
    importFile
  }
}

export function useDashboardStats(entity?: string, period?: string) {
  const [stats, setStats] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const { entity: userEntity, period: userPeriod } = useAuth()

  useEffect(() => {
    const fetchStats = async () => {
      try {
        setLoading(true)
        setError(null)
        
        // Use user's entity and period as defaults
        const effectiveEntity = entity || userEntity || 'ENT_001'
        const effectivePeriod = period || userPeriod || '2024-01'
        
        console.log(`📊 Fetching dashboard stats for entity: ${effectiveEntity}, period: ${effectivePeriod}`)
        const response = await dashboardApi.getStats(effectiveEntity, effectivePeriod)
        setStats(response)
        console.log('✅ Dashboard stats loaded:', response)
      } catch (err) {
        console.error('❌ Dashboard stats API failed:', err)
        
        // Show error but also provide fallback data
        setError(err instanceof Error ? err.message : 'Erreur lors du chargement des statistiques')
        
        // Fallback data if API fails
        setStats({
          reconciliationRate: '0%',
          pendingDiscrepancies: 0,
          averageAge: '0 j',
          unlocks: 0,
          totalAmount: 0,
          totalRows: 0
        })
      } finally {
        setLoading(false)
      }
    }

    fetchStats()
  }, [entity, period, userEntity, userPeriod])

  return { stats, loading, error }
}