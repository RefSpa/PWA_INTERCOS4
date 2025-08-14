import { Building2, TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { formatCurrency } from '@/lib/utils'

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
}

const defaultSummaries: EntitySummary[] = [
  {
    entityA: 'ENT_001',
    entityB: 'ENT_002', 
    discrepancy: 120000,
    status: 'en-cours',
    lastUpdate: '2025-08-14T10:30:00Z',
    reconciliationRate: 78
  },
  {
    entityA: 'ENT_001',
    entityB: 'ENT_003',
    discrepancy: 0,
    status: 'reconcilie',
    lastUpdate: '2025-08-13T16:45:00Z',
    reconciliationRate: 100
  },
  {
    entityA: 'ENT_002',
    entityB: 'ENT_004',
    discrepancy: 45000,
    status: 'ouvert',
    lastUpdate: '2025-08-14T08:15:00Z',
    reconciliationRate: 65
  },
  {
    entityA: 'ENT_003',
    entityB: 'ENT_005',
    discrepancy: 250000,
    status: 'bloque',
    lastUpdate: '2025-08-12T14:20:00Z',
    reconciliationRate: 45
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

export function SummaryPanel({ summaries = defaultSummaries }: SummaryPanelProps) {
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
          {summaries.map((summary, index) => {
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
          })}
        </div>
      </CardContent>
    </Card>
  )
}