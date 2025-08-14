import { AlertTriangle, Clock, CheckCircle, XCircle, Info } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { cn } from '@/lib/utils'

interface Alert {
  id: string
  type: 'error' | 'warning' | 'info' | 'success'
  title: string
  message: string
  timestamp: string
  entity?: string
}

interface AlertsPanelProps {
  alerts?: Alert[]
}

const alertConfig = {
  error: {
    icon: XCircle,
    className: 'text-red-600 bg-red-50 border-red-200',
    badgeVariant: 'destructive' as const
  },
  warning: {
    icon: AlertTriangle,
    className: 'text-orange-600 bg-orange-50 border-orange-200',
    badgeVariant: 'secondary' as const
  },
  info: {
    icon: Info,
    className: 'text-blue-600 bg-blue-50 border-blue-200',
    badgeVariant: 'outline' as const
  },
  success: {
    icon: CheckCircle,
    className: 'text-green-600 bg-green-50 border-green-200',
    badgeVariant: 'outline' as const
  }
}

const defaultAlerts: Alert[] = [
  {
    id: '1',
    type: 'warning',
    title: 'Approche cut-off',
    message: 'Cut-off dans 5 jours pour la période en cours',
    timestamp: '2025-08-14T10:30:00Z',
    entity: 'ENT_001'
  },
  {
    id: '2',
    type: 'error',
    title: 'Écarts critiques',
    message: '3 écarts dépassent le seuil critique de 50 000 MAD',
    timestamp: '2025-08-14T09:15:00Z',
  },
  {
    id: '3',
    type: 'info',
    title: 'Relances envoyées',
    message: '7 relances automatiques envoyées (délai 24-48h)',
    timestamp: '2025-08-14T08:00:00Z',
  },
  {
    id: '4',
    type: 'success',
    title: 'Réconciliation terminée',
    message: 'ENT_002 ↔ ENT_003 - Taux de lettrage: 100%',
    timestamp: '2025-08-13T16:45:00Z',
    entity: 'ENT_002'
  }
]

export function AlertsPanel({ alerts = defaultAlerts }: AlertsPanelProps) {
  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
    
    if (diffHours < 1) return 'Il y a moins d\'1h'
    if (diffHours < 24) return `Il y a ${diffHours}h`
    
    const diffDays = Math.floor(diffHours / 24)
    return `Il y a ${diffDays}j`
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <AlertTriangle className="h-5 w-5 text-orange-600" />
          Alertes & Jalons
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {alerts.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <CheckCircle className="h-12 w-12 mx-auto mb-3 text-green-500" />
            <p className="text-sm">Aucune alerte active</p>
          </div>
        ) : (
          alerts.map((alert) => {
            const config = alertConfig[alert.type]
            const Icon = config.icon
            
            return (
              <div
                key={alert.id}
                className={cn(
                  "flex items-start gap-3 p-4 rounded-lg border",
                  config.className
                )}
              >
                <Icon className="h-5 w-5 mt-0.5 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between mb-1">
                    <h4 className="text-sm font-medium">{alert.title}</h4>
                    <div className="flex items-center gap-2">
                      {alert.entity && (
                        <Badge variant="outline" className="text-xs">
                          {alert.entity}
                        </Badge>
                      )}
                      <Badge variant={config.badgeVariant} className="text-xs">
                        {alert.type.toUpperCase()}
                      </Badge>
                    </div>
                  </div>
                  <p className="text-sm mb-2">{alert.message}</p>
                  <div className="flex items-center gap-2 text-xs opacity-75">
                    <Clock className="h-3 w-3" />
                    {formatTimestamp(alert.timestamp)}
                  </div>
                </div>
              </div>
            )
          })
        )}
      </CardContent>
    </Card>
  )
}