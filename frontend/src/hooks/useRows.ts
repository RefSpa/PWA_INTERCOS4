import { useState, useEffect } from 'react'
import { rowsApi, dashboardApi } from '@/services/api'
import { ImportRow } from '@/mocks/handlers'

export function useRows(filters?: { periode?: string; entite?: string; status?: string }) {
  const [rows, setRows] = useState<ImportRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchRows = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await rowsApi.getAll(filters)
      setRows(response.data || [])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur lors du chargement')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchRows()
  }, [filters?.periode, filters?.entite, filters?.status])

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
      const response = await rowsApi.import(file)
      await fetchRows() // Refresh data
      return response
    } catch (err) {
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

  useEffect(() => {
    const fetchStats = async () => {
      try {
        setLoading(true)
        setError(null)
        const response = await dashboardApi.getStats(entity, period)
        setStats(response)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Erreur lors du chargement des statistiques')
      } finally {
        setLoading(false)
      }
    }

    fetchStats()
  }, [entity, period])

  return { stats, loading, error }
}