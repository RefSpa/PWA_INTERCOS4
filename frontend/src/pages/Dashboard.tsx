import { 
  TrendingUp, 
  AlertTriangle, 
  Clock, 
  Unlock,
  DollarSign,
  FileText,
  Users,
  Target
} from 'lucide-react'

import { StatsGrid, StatsCard } from '@/components/dashboard/StatsCard'
import { AlertsPanel } from '@/components/dashboard/AlertsPanel'
import { SummaryPanel } from '@/components/dashboard/SummaryPanel'
import { useAuth } from '@/store/auth'
import { useDashboardStats } from '@/hooks/useRows'
import { formatCurrency } from '@/lib/utils'

export default function Dashboard() {
  const { role, entity, period } = useAuth()
  const { stats, loading, error } = useDashboardStats(entity || undefined, period)

  if (loading) {
    return (
      <div className="space-y-6">
        <StatsGrid>
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-32 bg-gray-200 animate-pulse rounded-xl" />
          ))}
        </StatsGrid>
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="h-96 bg-gray-200 animate-pulse rounded-xl" />
          <div className="h-96 bg-gray-200 animate-pulse rounded-xl" />
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <AlertTriangle className="h-12 w-12 text-red-500 mx-auto mb-4" />
        <p className="text-gray-600">Erreur lors du chargement du tableau de bord</p>
        <p className="text-sm text-gray-500">{error}</p>
      </div>
    )
  }

  const getRoleContext = () => {
    switch (role) {
      case 'filiale':
        return {
          title: 'Vue Filiale',  //  `Vue Filiale - ${entity}`,
          subtitle: `Période: ${period} — Vos déclarations et réconciliations`
        }
      case 'siege':
        return {
          title: 'Vue Siège',
          subtitle: `Période: ${period} — Pilotage opérationnel global`
        }
      case 'direction':
        return {
          title: 'Vue Direction', 
          subtitle: `Période: ${period} — Vision stratégique et KPI`
        }
      default:
        return {
          title: 'Tableau de bord',
          subtitle: `Période: ${period}`
        }
    }
  }

  const context = getRoleContext()

  return (
    <div className="space-y-8">
      {/* Context Header */}
      <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl p-2 border border-blue-100">
        <div className="flex items-baseline gap-10">
          <h2 className="text-xl font-semibold text-gray-900 mb-2">{context.title}</h2>
          {entity && (
            <div className="mt-3 inline-flex items-center gap-2 px-3 py-1 bg-white rounded-lg border border-blue-200">
              <Users className="h-4 w-4 text-blue-600" />
              <span className="text-sm font-medium text-gray-700">Entité: {entity}</span>
            </div>
          )}
          <p className="text-gray-600">{context.subtitle}</p>          
        </div>        
      </div>

      {/* Key Metrics */}
      <StatsGrid>
        <StatsCard
          title="Taux de lettrage"
          value={stats?.reconciliationRate || "78%"}
          description="Pourcentage d'opérations réconciliées"
          icon={<Target className="h-4 w-4" />}
          trend={{
            value: 5,
            label: "vs période précédente",
            isPositive: true
          }}
        />
        
        <StatsCard
          title="Écarts non justifiés"
          value={stats?.pendingDiscrepancies || 12}
          description="Nécessitent une action"
          icon={<AlertTriangle className="h-4 w-4" />}
          trend={{
            value: -15,
            label: "vs période précédente",
            isPositive: true
          }}
        />

        
        <StatsCard
          title="Montant total opérations"
          value={stats?.totalAmount || 0}
          description="Amélioration C.A"
          icon={<AlertTriangle className="h-4 w-4" />}
          trend={{
            value: 10,
            label: "vs période précédente",
            isPositive: true
          }}
        />

        <StatsCard
          title="Nombre opérations"
          value={stats?.totalRows || 0}
          description="Amélioration Nb Op."
          icon={<AlertTriangle className="h-4 w-4" />}
          trend={{
            value: 10,
            label: "vs période précédente",
            isPositive: true
          }}
        />

        {/* <StatsCard
          title="Âge moyen des écarts"
          value={stats?.averageAge || "24 j"}
          description="Temps de résolution moyen"
          icon={<Clock className="h-4 w-4" />}
          trend={{
            value: -8,
            label: "vs période précédente",
            isPositive: true
          }}
        />
        
        <StatsCard
          title="Déverrouillages"
          value={stats?.unlocks || 2}
          description="Actions exceptionnelles"
          icon={<Unlock className="h-4 w-4" />}
        /> */}
      </StatsGrid>

      {/* Additional Metrics for Different Roles */}
      {role === 'direction' && (
        <StatsGrid className="lg:grid-cols-3">
          <StatsCard
            title="Volume total"
            value={formatCurrency(stats?.totalAmount || 0)}
            description="Montant MAD traité ce mois"
            icon={<DollarSign className="h-4 w-4" />}
          />
          
          <StatsCard
            title="Lignes traitées"
            value={(stats?.totalRows || 1245).toLocaleString()}
            description="Nombre d'opérations"
            icon={<FileText className="h-4 w-4" />}
            trend={{
              value: 12,
              label: "vs mois dernier",
              isPositive: true
            }}
          />
          
          <StatsCard
            title="Entités actives"
            value="47/60"
            description="Filiales ayant soumis"
            icon={<Users className="h-4 w-4" />}
          />
        </StatsGrid>
      )}

      {/* Main Content Panels */}
      <div className="grid lg:grid-cols-2 gap-8">
        <SummaryPanel />
        <AlertsPanel />
      </div>

      {/* Performance Chart Section (Role-specific) */}
      {role === 'direction' && (
        <div className="bg-white rounded-xl p-6 border shadow-sm">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-blue-600" />
            Évolution des performances
          </h3>
          <div className="h-64 flex items-center justify-center bg-gray-50 rounded-lg">
            <div className="text-center">
              <TrendingUp className="h-12 w-12 text-gray-400 mx-auto mb-3" />
              <p className="text-gray-500">Graphique d'évolution des KPI</p>
              <p className="text-sm text-gray-400">Integration Recharts à venir</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}