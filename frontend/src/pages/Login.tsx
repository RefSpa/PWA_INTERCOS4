import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Building2, User, ArrowRight, Shield, Globe, BarChart3 } from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { useAuth, Role } from '@/store/auth'

const profiles = [
  {
    role: 'filiale' as Role,
    title: 'Filiale',
    description: 'Accès aux fonctions de déclaration et réconciliation bilatérale',
    icon: Building2,
    color: 'bg-blue-500',
    features: [
      'Import et validation des données',
      'Réconciliation avec contreparties',
      'Suivi des écarts et justifications',
      'Soumission et validation'
    ],
    entities: ['DISLOG', 'HMI', 'KPH']
  },
  {
    role: 'siege' as Role,
    title: 'Siège',
    description: 'Pilotage opérationnel et arbitrage des processus',
    icon: Shield,
    color: 'bg-orange-500',
    features: [
      'Vue consolidée multi-entités',
      'Arbitrage des désaccords',
      'Contrôle qualité des justifications',
      'Gestion des déverrouillages'
    ],
    entities: []
  },
  {
    role: 'direction' as Role,
    title: 'Direction',
    description: 'Vision stratégique et indicateurs de performance globaux',
    icon: BarChart3,
    color: 'bg-purple-500',
    features: [
      'KPI et métriques de performance',
      'Analyse multi-dimensionnelle',
      'Exports et reporting avancés',
      'Vue historique et tendances'
    ],
    entities: []
  }
]

export default function Login() {
  const { role, loginAs, isLoading } = useAuth()
  const [selectedProfile, setSelectedProfile] = useState<Role | null>(null)
  const [selectedEntity, setSelectedEntity] = useState<string>('')

  // Redirect if already logged in
  if (role) {
    return <Navigate to="/dashboard" replace />
  }

  const handleLogin = async () => {
    if (selectedProfile && !isLoading) {
      await loginAs(selectedProfile, selectedEntity || undefined)
    }
  }

  const selectedProfileData = profiles.find(p => p.role === selectedProfile)

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-purple-50 to-pink-50 flex items-center justify-center p-4">
      <div className="w-full max-w-6xl">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-3 mb-6">
            {/* <div className="w-12 h-12 bg-gradient-to-br from-blue-600 to-purple-600 rounded-xl flex items-center justify-center"> */}
              {/* <Building2 className="h-7 w-7 text-white" /> */}
                <img src="/logo2.png" alt="icon" className="h-12 w-13 pt-2" />
            {/* </div> */}
            <div>
              <h1 className="text-4xl font-bold text-gray-900">INTERCOS</h1>
              <p className="text-lg text-gray-600">Réconciliation Intragroupe</p>
            </div>
          </div>
          
          {/* <div className="max-w-2xl mx-auto">
            <h2 className="text-2xl font-semibold text-gray-800 mb-3">
              Choisissez votre profil d'accès
            </h2>
            <p className="text-gray-600">
              Accédez à l'application avec les droits correspondant à votre rôle dans le processus de réconciliation
            </p>
          </div> */}
        </div>

        {/* Profile Selection */}
        <div className="grid md:grid-cols-3 gap-6 mb-4">
          {profiles.map((profile) => {
            const Icon = profile.icon
            const isSelected = selectedProfile === profile.role
            
            return (
              <Card 
                key={profile.role}
                className={`cursor-pointer transition-all duration-200 hover:shadow-lg ${
                  isSelected 
                    ? 'ring-2 ring-blue-500 shadow-lg transform scale-105' 
                    : 'hover:scale-102'
                }`}
                onClick={() => setSelectedProfile(profile.role)}
              >
                <CardHeader className="text-center pb-4">
                  <div className={`w-16 h-16 ${profile.color} rounded-xl mx-auto mb-4 flex items-center justify-center`}>
                    <Icon className="h-8 w-8 text-white" />
                  </div>
                  <CardTitle className="text-xl mb-2">{profile.title}</CardTitle>
                  <p className="text-sm text-gray-600">{profile.description}</p>
                </CardHeader>
                
                <CardContent className="pt-0">
                  <div className="space-y-2">
                    {profile.features.map((feature, idx) => (
                      <div key={idx} className="flex items-center gap-2 text-sm text-gray-700">
                        <div className="w-1.5 h-1.5 bg-blue-500 rounded-full flex-shrink-0" />
                        {feature}
                      </div>
                    ))}
                  </div>

                  {profile.entities.length > 0 && (
                    <div className="mt-4 pt-4 border-t">
                      <p className="text-xs font-medium text-gray-500 mb-2">Entités disponibles:</p>
                      <div className="flex flex-wrap gap-1">
                        {profile.entities.slice(0, 3).map((entity) => (
                          <Badge key={entity} variant="outline" className="text-xs">
                            {entity}
                          </Badge>
                        ))}
                        {profile.entities.length > 3 && (
                          <Badge variant="outline" className="text-xs">
                            +{profile.entities.length - 3}
                          </Badge>
                        )}
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            )
          })}
        </div>

        {/* Entity Selection (for Filiale) */}
        {selectedProfile === 'filiale' && selectedProfileData && (
          <Card className="mb-8 animate-fade-in">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Globe className="h-5 w-5 text-blue-600" />
                Sélection de l'entité
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                {selectedProfileData.entities.map((entity) => (
                  <Button
                    key={entity}
                    variant={selectedEntity === entity ? 'default' : 'outline'}
                    onClick={() => setSelectedEntity(entity)}
                    className="w-full"
                  >
                    {entity}
                  </Button>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Login Button */}
        <div className="text-center">
          <Button 
            size="lg"
            onClick={handleLogin}
            disabled={!selectedProfile || isLoading}
            className="px-8 py-3 text-lg flex items-center gap-3 mx-auto"
          >
            <User className="h-5 w-5" />
            {isLoading ? 'Connexion...' : 'Accéder à l\'application'}
            <ArrowRight className="h-5 w-5" />
          </Button>

          {selectedProfile && (
            <p className="mt-4 text-sm text-gray-600">
              Connexion en tant que <strong>{selectedProfileData?.title}</strong>
              {selectedEntity && (
                <span> pour l'entité <strong>{selectedEntity}</strong></span>
              )}
            </p>
          )}
        </div>

        {/* Footer */}
        <div className="mt-4 text-center">
          <div className="inline-flex items-center gap-4 px-6 py-3 bg-white/80 rounded-full border border-gray-200 backdrop-blur-sm">
            <div className="flex items-center gap-2 text-sm text-gray-600">
              <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
              <span>Système opérationnel</span>
            </div>
            <div className="w-1 h-1 bg-gray-300 rounded-full" />
            <div className="text-sm text-gray-600">
              Version 1.1 - Août 2025
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}