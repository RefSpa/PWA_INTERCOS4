import { Building2, TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { formatCurrency } from '@/lib/utils'
import { useState, useEffect } from 'react'
import { dashboardApi } from '@/services/api'
import { useAuth } from '@/store/auth'

interface EntitySummary {
  entityA: string
  entityB: string
  discrepancy: number
  status: 'en-cours' | 'reconcilie' | 'ouvert' | 'bloque'
  lastUpdate: string
  reconciliationRate: number
}

interface SummaryPanelProps {
  summaries?: EntitySummary[]
  period?: string
}

interface EntitySummary {
  entityA: string
  entityB: string
  discrepancy: number
  status: 'en-cours' | 'reconcilie' | 'ouvert' | 'bloque'
  lastUpdate: string
  reconciliationRate: number
}

const defaultSummaries: EntitySummary[] = [
  {
    entityA: 'DISLOG',
    entityB: 'HMI', 
    discrepancy: 120000,
    status: 'en-cours',
    lastUpdate: '2025-08-14T10:30:00Z',
    reconciliationRate: 78
  },
  {
    entityA: 'DISLOG',
    entityB: 'KPH',
    discrepancy: 0,
    status: 'reconcilie',
    lastUpdate: '2025-08-13T16:45:00Z',
    reconciliationRate: 100
  },
  {
    entityA: 'HMI',
    entityB: 'KPH',
    discrepancy: 45000,
    status: 'ouvert',
    lastUpdate: '2025-08-14T08:15:00Z',
    reconciliationRate: 65
  }
]

const statusConfig = {
  'en-cours': {
    label: 'En cours',
    className: 'bg-orange-100 text-orange-800 border-orange-200',
    icon: TrendingUp
  },
  'reconcilie': {
    label: 'Réconcilié',
    className: 'bg-green-100 text-green-800 border-green-200',
    icon: TrendingUp
  },
  'ouvert': {
    label: 'Ouvert',
    className: 'bg-blue-100 text-blue-800 border-blue-200',
    icon: Minus
  },
  'bloque': {
    label: 'Bloqué',
    className: 'bg-red-100 text-red-800 border-red-200',
    icon: TrendingDown
  }
}

export function SummaryPanel({ summaries, period }: SummaryPanelProps) {
  const [entitySummaries, setEntitySummaries] = useState<EntitySummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const { period: userPeriod } = useAuth()

  useEffect(() => {
    const fetchEntitySummaries = async () => {
      try {
        setLoading(true)
        setError(null)
        
        const effectivePeriod = period || userPeriod || '2024-01'
        console.log(`📊 Fetching entity summaries for period: ${effectivePeriod}`)
        
        const response = await dashboardApi.getEntitySummaries(effectivePeriod);
        const appendedResponse = response.concat(defaultSummaries)
        setEntitySummaries(response)
        console.log('✅ Appended Entity summaries loaded:', appendedResponse)
      } catch (err) {
        console.error('❌ Entity summaries API failed:', err)
        setError(err instanceof Error ? err.message : 'Erreur lors du chargement des synthèses')
        
        // Fallback: empty array if API fails
        setEntitySummaries([])
      } finally {
        setLoading(false)
      }
    }

    // Only fetch if summaries are not provided as props
    if (!summaries) {
      fetchEntitySummaries()
    } else {
      setEntitySummaries(summaries)
      setLoading(false)
    }
  }, [summaries, period, userPeriod])

  const formatTimestamp = (timestamp: string) => {
    return new Intl.DateTimeFormat('fr-FR', {
      day: '2-digit',
      month: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    }).format(new Date(timestamp))
  }

  const getDiscrepancyColor = (amount: number) => {
    if (amount === 0) return 'text-green-600'
    if (amount > 100000) return 'text-red-600'
    return 'text-orange-600'
  }

  if (loading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Building2 className="h-5 w-5 text-blue-600" />
            Synthèse par entité / contrepartie
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="flex items-center justify-between p-4 rounded-lg border bg-gray-50/50 animate-pulse">
                <div className="flex items-center gap-4">
                  <div className="h-4 bg-gray-200 rounded w-24"></div>
                  <div className="h-4 bg-gray-200 rounded w-32"></div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="h-4 bg-gray-200 rounded w-20"></div>
                  <div className="h-6 bg-gray-200 rounded w-16"></div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
  <div >
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Building2 className="h-5 w-5 text-blue-600" />
          Synthèse par entité / contrepartie
        </CardTitle>
      </CardHeader>
      <CardContent>
        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md">
            <p className="text-sm text-red-600">⚠️ {error}</p>
          </div>
        )}
        
        <div className="space-y-4">
          {entitySummaries.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <Building2 className="h-12 w-12 mx-auto mb-3 text-gray-300" />
              <p className="text-sm">Aucune synthèse disponible</p>
              <p className="text-xs text-gray-400 mt-1">
                Les synthèses apparaîtront après import et soumission des déclarations
              </p>
            </div>
          ) : (
            entitySummaries.map((summary, index) => {
              const config = statusConfig[summary.status]
              const StatusIcon = config.icon
              
              return (
                <div
                  key={index}
                  className="flex items-center justify-between p-4 rounded-lg border bg-gray-50/50 hover:bg-gray-100/50 transition-colors"
                >
                  <div className="flex items-center gap-4">
                    <div className="flex items-center gap-2 text-sm font-medium">
                      <span className="text-gray-900">{summary.entityA}</span>
                      <span className="text-gray-400">↔</span>
                      <span className="text-gray-900">{summary.entityB}</span>
                    </div>
                    
                    <div className="flex items-center gap-3">
                      <div className="text-sm">
                        <span className="text-gray-500">Écart:</span>
                        <span className={`ml-1 font-medium ${getDiscrepancyColor(summary.discrepancy)}`}>
                          {formatCurrency(summary.discrepancy)}
                        </span>
                      </div>
                      
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-gray-500">Lettrage:</span>
                        <div className="flex items-center gap-1">
                          <span className="text-sm font-medium">{summary.reconciliationRate}%</span>
                          <div className="w-16 h-2 bg-gray-200 rounded-full overflow-hidden">
                            <div 
                              className={`h-full transition-all duration-300 ${
                                summary.reconciliationRate >= 90 ? 'bg-green-500' :
                                summary.reconciliationRate >= 70 ? 'bg-orange-500' : 'bg-red-500'
                              }`}
                              style={{ width: `${summary.reconciliationRate}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    <div className="text-xs text-gray-500">
                      MAJ: {formatTimestamp(summary.lastUpdate)}
                    </div>
                    
                    <Badge className={`inline-flex items-center gap-1 ${config.className}`}>
                      <StatusIcon className="h-3 w-3" />
                      {config.label}
                    </Badge>
                  </div>
                </div>
              )
            })
          )}
        </div>
      </CardContent>
    </Card>

     <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Building2 className="h-5 w-5 text-blue-600" />
          Exemples supplémentaires pour démonstration
        </CardTitle>
      </CardHeader>
      <CardContent>
          {defaultSummaries.map((summary, index) => {
              const config = statusConfig[summary.status]
              const StatusIcon = config.icon
              
              return (
                <div
                  key={index}
                  className="flex items-center justify-between p-4 rounded-lg border bg-gray-50/50 hover:bg-gray-100/50 transition-colors"
                >
                  <div className="flex items-center gap-4">
                    <div className="flex items-center gap-2 text-sm font-medium">
                      <span className="text-gray-900">{summary.entityA}</span>
                      <span className="text-gray-400">↔</span>
                      <span className="text-gray-900">{summary.entityB}</span>
                    </div>
                    
                    <div className="flex items-center gap-3">
                      <div className="text-sm">
                        <span className="text-gray-500">Écart:</span>
                        <span className={`ml-1 font-medium ${getDiscrepancyColor(summary.discrepancy)}`}>
                          {formatCurrency(summary.discrepancy)}
                        </span>
                      </div>
                      
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-gray-500">Lettrage:</span>
                        <div className="flex items-center gap-1">
                          <span className="text-sm font-medium">{summary.reconciliationRate}%</span>
                          <div className="w-16 h-2 bg-gray-200 rounded-full overflow-hidden">
                            <div 
                              className={`h-full transition-all duration-300 ${
                                summary.reconciliationRate >= 90 ? 'bg-green-500' :
                                summary.reconciliationRate >= 70 ? 'bg-orange-500' : 'bg-red-500'
                              }`}
                              style={{ width: `${summary.reconciliationRate}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    <div className="text-xs text-gray-500">
                      MAJ: {formatTimestamp(summary.lastUpdate)}
                    </div>
                    
                    <Badge className={`inline-flex items-center gap-1 ${config.className}`}>
                      <StatusIcon className="h-3 w-3" />
                      {config.label}
                    </Badge>
                  </div>
                </div>
              )
            })

          }        
      </CardContent>
    </Card> 
  </div> 
  )
}


// import { Building2, TrendingUp, TrendingDown, Minus } from 'lucide-react'
// import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
// import { Badge } from '@/components/ui/Badge'
// import { formatCurrency } from '@/lib/utils'

// interface EntitySummary {
//   entityA: string
//   entityB: string
//   discrepancy: number
//   status: 'en-cours' | 'reconcilie' | 'ouvert' | 'bloque'
//   lastUpdate: string
//   reconciliationRate: number
// }

// interface SummaryPanelProps {
//   summaries?: EntitySummary[]
// }

// const defaultSummaries: EntitySummary[] = [
//   {
//     entityA: 'DISLOG',
//     entityB: 'HMI', 
//     discrepancy: 120000,
//     status: 'en-cours',
//     lastUpdate: '2025-08-14T10:30:00Z',
//     reconciliationRate: 78
//   },
//   {
//     entityA: 'DISLOG',
//     entityB: 'KPH',
//     discrepancy: 0,
//     status: 'reconcilie',
//     lastUpdate: '2025-08-13T16:45:00Z',
//     reconciliationRate: 100
//   },
//   {
//     entityA: 'HMI',
//     entityB: 'KPH',
//     discrepancy: 45000,
//     status: 'ouvert',
//     lastUpdate: '2025-08-14T08:15:00Z',
//     reconciliationRate: 65
//   }
// ]

// const statusConfig = {
//   'en-cours': {
//     label: 'En cours',
//     className: 'bg-orange-100 text-orange-800 border-orange-200',
//     icon: TrendingUp
//   },
//   'reconcilie': {
//     label: 'Réconcilié',
//     className: 'bg-green-100 text-green-800 border-green-200',
//     icon: TrendingUp
//   },
//   'ouvert': {
//     label: 'Ouvert',
//     className: 'bg-blue-100 text-blue-800 border-blue-200',
//     icon: Minus
//   },
//   'bloque': {
//     label: 'Bloqué',
//     className: 'bg-red-100 text-red-800 border-red-200',
//     icon: TrendingDown
//   }
// }

// export function SummaryPanel({ summaries = defaultSummaries }: SummaryPanelProps) {
//   const formatTimestamp = (timestamp: string) => {
//     return new Intl.DateTimeFormat('fr-FR', {
//       day: '2-digit',
//       month: '2-digit',
//       hour: '2-digit',
//       minute: '2-digit'
//     }).format(new Date(timestamp))
//   }

//   const getDiscrepancyColor = (amount: number) => {
//     if (amount === 0) return 'text-green-600'
//     if (amount > 100000) return 'text-red-600'
//     return 'text-orange-600'
//   }

//   return (
//     <Card>
//       <CardHeader>
//         <CardTitle className="flex items-center gap-2">
//           <Building2 className="h-5 w-5 text-blue-600" />
//           Synthèse par filiale / contrepartie
//         </CardTitle>
//       </CardHeader>
//       <CardContent>
//         <div className="space-y-4">
//           {summaries.map((summary, index) => {
//             const config = statusConfig[summary.status]
//             const StatusIcon = config.icon
            
//             return (
//               <div
//                 key={index}
//                 className="flex items-center justify-between p-4 rounded-lg border bg-gray-50/50 hover:bg-gray-100/50 transition-colors"
//               >
//                 <div className="flex items-center gap-4">
//                   <div className="flex items-center gap-2 text-sm font-medium">
//                     <span className="text-gray-900">{summary.entityA}</span>
//                     <span className="text-gray-400">↔</span>
//                     <span className="text-gray-900">{summary.entityB}</span>
//                   </div>
                  
//                   <div className="flex items-center gap-3">
//                     <div className="text-sm">
//                       <span className="text-gray-500">Écart:</span>
//                       <span className={`ml-1 font-medium ${getDiscrepancyColor(summary.discrepancy)}`}>
//                         {formatCurrency(summary.discrepancy)}
//                       </span>
//                     </div>
                    
//                     <div className="flex items-center gap-2">
//                       <span className="text-xs text-gray-500">Lettrage:</span>
//                       <div className="flex items-center gap-1">
//                         <span className="text-sm font-medium">{summary.reconciliationRate}%</span>
//                         <div className="w-16 h-2 bg-gray-200 rounded-full overflow-hidden">
//                           <div 
//                             className={`h-full transition-all duration-300 ${
//                               summary.reconciliationRate >= 90 ? 'bg-green-500' :
//                               summary.reconciliationRate >= 70 ? 'bg-orange-500' : 'bg-red-500'
//                             }`}
//                             style={{ width: `${summary.reconciliationRate}%` }}
//                           />
//                         </div>
//                       </div>
//                     </div>
//                   </div>
//                 </div>

//                 <div className="flex items-center gap-3">
//                   <div className="text-xs text-gray-500">
//                     MAJ: {formatTimestamp(summary.lastUpdate)}
//                   </div>
                  
//                   <Badge className={`inline-flex items-center gap-1 ${config.className}`}>
//                     <StatusIcon className="h-3 w-3" />
//                     {config.label}
//                   </Badge>
//                 </div>
//               </div>
//             )
//           })}
//         </div>
//       </CardContent>
//     </Card>
//   )
// }