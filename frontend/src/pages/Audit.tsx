import { useState, useEffect } from 'react'
import { 
  History, 
  Search, 
  Filter, 
  Download, 
  Calendar,
  User,
  Activity,
  FileText,
  ChevronRight,
  Clock
} from 'lucide-react'

import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/Table'

import { auditApi } from '@/services/api'
import { useAuth } from '@/store/auth'
import { formatDate } from '@/lib/utils'

interface AuditLog {
  id: string
  userId: string
  action: string
  entityId: string
  timestamp: string
  details: any
}

const actionLabels: Record<string, { label: string; color: string; icon: any }> = {
  CREATE_ROW: { 
    label: 'Création ligne', 
    color: 'bg-green-100 text-green-800 border-green-200',
    icon: FileText
  },
  UPDATE_ROW: { 
    label: 'Modification ligne', 
    color: 'bg-blue-100 text-blue-800 border-blue-200',
    icon: FileText
  },
  DELETE_ROW: { 
    label: 'Suppression ligne', 
    color: 'bg-red-100 text-red-800 border-red-200',
    icon: FileText
  },
  SUBMIT_DECLARATION: { 
    label: 'Soumission déclaration', 
    color: 'bg-purple-100 text-purple-800 border-purple-200',
    icon: Activity
  },
  VALIDATE_DECLARATION: { 
    label: 'Validation déclaration', 
    color: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    icon: Activity
  },
  RECONCILE: { 
    label: 'Réconciliation', 
    color: 'bg-orange-100 text-orange-800 border-orange-200',
    icon: Activity
  }
}

export default function Audit() {
  const { entity, period } = useAuth()
  const [logs, setLogs] = useState<AuditLog[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filters, setFilters] = useState({
    entity: entity || '',
    action: '',
    dateFrom: '',
    dateTo: ''
  })
  const [pagination, setPagination] = useState({
    page: 1,
    limit: 20,
    total: 0,
    totalPages: 0
  })

  const fetchLogs = async () => {
    try {
      setLoading(true)
      setError(null)
      
      const response = await auditApi.getLogs({
        entity: filters.entity || undefined,
        page: pagination.page,
        limit: pagination.limit
      })
      
      setLogs(response.data || [])
      setPagination(prev => ({
        ...prev,
        total: response.meta?.total || 0,
        totalPages: response.meta?.totalPages || 0
      }))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur lors du chargement')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchLogs()
  }, [filters.entity, pagination.page])

  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp)
    return {
      date: new Intl.DateTimeFormat('fr-FR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric'
      }).format(date),
      time: new Intl.DateTimeFormat('fr-FR', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      }).format(date)
    }
  }

  const getActionConfig = (action: string) => {
    return actionLabels[action] || { 
      label: action, 
      color: 'bg-gray-100 text-gray-800 border-gray-200',
      icon: Activity
    }
  }

  const handleExport = () => {
    // Mock export functionality
    const csvContent = [
      ['Date', 'Heure', 'Utilisateur', 'Action', 'Entité', 'Détails'],
      ...logs.map(log => {
        const { date, time } = formatTimestamp(log.timestamp)
        const actionConfig = getActionConfig(log.action)
        return [
          date,
          time,
          log.userId,
          actionConfig.label,
          log.entityId,
          JSON.stringify(log.details)
        ]
      })
    ].map(row => row.join(',')).join('\n')

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
    const link = document.createElement('a')
    const url = URL.createObjectURL(blob)
    link.setAttribute('href', url)
    link.setAttribute('download', `audit_${period}_${new Date().toISOString().split('T')[0]}.csv`)
    link.style.visibility = 'hidden'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  }

  if (loading && logs.length === 0) {
    return (
      <div className="space-y-6">
        <div className="h-32 bg-gray-200 animate-pulse rounded-xl" />
        <div className="h-96 bg-gray-200 animate-pulse rounded-xl" />
      </div>
    )
  }

  return (
    <div className="space-y-8">
      {/* Header with Stats */}
      <div className="grid md:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-100 rounded-lg">
                <History className="h-5 w-5 text-blue-600" />
              </div>
              <div>
                <div className="text-2xl font-bold text-gray-900">{pagination.total}</div>
                <div className="text-sm text-gray-600">Actions totales</div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-green-100 rounded-lg">
                <User className="h-5 w-5 text-green-600" />
              </div>
              <div>
                <div className="text-2xl font-bold text-gray-900">
                  {new Set(logs.map(log => log.userId)).size}
                </div>
                <div className="text-sm text-gray-600">Utilisateurs actifs</div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-purple-100 rounded-lg">
                <Activity className="h-5 w-5 text-purple-600" />
              </div>
              <div>
                <div className="text-2xl font-bold text-gray-900">
                  {logs.filter(log => log.action.includes('DECLARATION')).length}
                </div>
                <div className="text-sm text-gray-600">Déclarations</div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-orange-100 rounded-lg">
                <Clock className="h-5 w-5 text-orange-600" />
              </div>
              <div>
                <div className="text-2xl font-bold text-gray-900">
                  {logs.filter(log => {
                    const logDate = new Date(log.timestamp)
                    const today = new Date()
                    return logDate.toDateString() === today.toDateString()
                  }).length}
                </div>
                <div className="text-sm text-gray-600">Aujourd'hui</div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-5 w-5 text-gray-600" />
            Filtres et recherche
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid md:grid-cols-4 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Entité
              </label>
              <select 
                value={filters.entity}
                onChange={(e) => setFilters(prev => ({ ...prev, entity: e.target.value }))}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="">Toutes les entités</option>
                <option value="ENT_001">ENT_001</option>
                <option value="ENT_002">ENT_002</option>
                <option value="ENT_003">ENT_003</option>
                <option value="ENT_004">ENT_004</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Type d'action
              </label>
              <select 
                value={filters.action}
                onChange={(e) => setFilters(prev => ({ ...prev, action: e.target.value }))}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="">Toutes les actions</option>
                {Object.entries(actionLabels).map(([key, config]) => (
                  <option key={key} value={key}>{config.label}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Date début
              </label>
              <input
                type="date"
                value={filters.dateFrom}
                onChange={(e) => setFilters(prev => ({ ...prev, dateFrom: e.target.value }))}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Date fin
              </label>
              <input
                type="date"
                value={filters.dateTo}
                onChange={(e) => setFilters(prev => ({ ...prev, dateTo: e.target.value }))}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>

          <div className="flex items-center justify-between mt-6">
            <div className="flex items-center gap-2">
              <Button variant="outline" onClick={fetchLogs} className="flex items-center gap-2">
                <Search className="h-4 w-4" />
                Rechercher
              </Button>
              <Button 
                variant="outline" 
                onClick={() => setFilters({ entity: '', action: '', dateFrom: '', dateTo: '' })}
              >
                Réinitialiser
              </Button>
            </div>

            <Button onClick={handleExport} className="flex items-center gap-2">
              <Download className="h-4 w-4" />
              Exporter CSV
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Audit Log Table */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <History className="h-5 w-5 text-indigo-600" />
            Piste d'audit complète
          </CardTitle>
        </CardHeader>
        <CardContent>
          {error ? (
            <div className="text-center py-8 text-red-600">
              <p>Erreur lors du chargement des logs d'audit</p>
              <p className="text-sm">{error}</p>
            </div>
          ) : logs.length === 0 ? (
            <div className="text-center py-12">
              <History className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-600">Aucun log d'audit trouvé</p>
            </div>
          ) : (
            <>
              <div className="border rounded-lg overflow-hidden">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Horodatage</TableHead>
                      <TableHead>Utilisateur</TableHead>
                      <TableHead>Action</TableHead>
                      <TableHead>Entité</TableHead>
                      <TableHead>Détails</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {logs.map((log) => {
                      const { date, time } = formatTimestamp(log.timestamp)
                      const actionConfig = getActionConfig(log.action)
                      const ActionIcon = actionConfig.icon

                      return (
                        <TableRow key={log.id} className="hover:bg-gray-50">
                          <TableCell>
                            <div>
                              <div className="font-medium text-gray-900">{date}</div>
                              <div className="text-sm text-gray-500">{time}</div>
                            </div>
                          </TableCell>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                                <User className="h-4 w-4 text-blue-600" />
                              </div>
                              <span className="font-medium">{log.userId}</span>
                            </div>
                          </TableCell>
                          <TableCell>
                            <Badge className={`inline-flex items-center gap-1 ${actionConfig.color}`}>
                              <ActionIcon className="h-3 w-3" />
                              {actionConfig.label}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            <span className="font-mono text-sm bg-gray-100 px-2 py-1 rounded">
                              {log.entityId}
                            </span>
                          </TableCell>
                          <TableCell>
                            <div className="max-w-xs">
                              {log.details?.reference && (
                                <div className="text-sm">
                                  <span className="font-medium">Réf:</span> {log.details.reference}
                                </div>
                              )}
                              {typeof log.details === 'object' && Object.keys(log.details).length > 0 && (
                                <details className="mt-1">
                                  <summary className="text-xs text-blue-600 cursor-pointer hover:text-blue-800">
                                    Voir détails
                                  </summary>
                                  <pre className="text-xs bg-gray-50 p-2 rounded mt-1 overflow-auto">
                                    {JSON.stringify(log.details, null, 2)}
                                  </pre>
                                </details>
                              )}
                            </div>
                          </TableCell>
                        </TableRow>
                      )
                    })}
                  </TableBody>
                </Table>
              </div>

              {/* Pagination */}
              {pagination.totalPages > 1 && (
                <div className="flex items-center justify-between mt-6">
                  <div className="text-sm text-gray-600">
                    Page {pagination.page} sur {pagination.totalPages} • {pagination.total} résultats
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={pagination.page <= 1}
                      onClick={() => setPagination(prev => ({ ...prev, page: prev.page - 1 }))}
                    >
                      Précédent
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={pagination.page >= pagination.totalPages}
                      onClick={() => setPagination(prev => ({ ...prev, page: prev.page + 1 }))}
                    >
                      Suivant
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  )
}