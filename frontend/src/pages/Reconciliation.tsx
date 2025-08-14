import { useState } from 'react'
import { 
  GitCompare, 
  Target, 
  Building2, 
  Calculator,
  CheckCircle,
  XCircle,
  AlertTriangle,
  ArrowUpDown,
  Eye,
  EyeOff,
  MessageSquare
} from 'lucide-react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/Table'

import { useAuth } from '@/store/auth'
import { reconciliationApi, submissionsApi } from '@/services/api'
import { formatCurrency, formatDate } from '@/lib/utils'

type ReconciliationView = 'globale' | 'comptable' | 'detaillee'

interface ReconciliationResult {
  matches: Array<{
    a: any
    b: any
    status: 'pending' | 'accepted' | 'rejected'
    comment?: string
  }>
  unmatchedA: any[]
  unmatchedB: any[]
  summary: {
    totalA: number
    totalB: number
    matched: number
    unmatchedA: number
    unmatchedB: number
  }
}

export default function Reconciliation() {
  const { entity, period } = useAuth()
  const [counterparty, setCounterparty] = useState('ENT_002')
  const [view, setView] = useState<ReconciliationView>('globale')
  const [result, setResult] = useState<ReconciliationResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [submissionStatus, setSubmissionStatus] = useState({
    submitted: false,
    validated: false,
    counterpartySubmitted: false
  })

  // Available counterparties (mock data)
  const counterparties = ['ENT_002', 'ENT_003', 'ENT_004', 'ENT_005', 'ENT_006']

  const handleReconcile = async () => {
    if (!entity) return
    
    try {
      setLoading(true)
      const response = await reconciliationApi.reconcile(entity, counterparty, period)
      setResult(response)
      toast.success('Réconciliation effectuée avec succès')
    } catch (err) {
      toast.error('Erreur lors de la réconciliation')
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async () => {
    if (!entity) return
    
    try {
      await submissionsApi.submit(entity, period)
      setSubmissionStatus(prev => ({ ...prev, submitted: true }))
      toast.success('Déclaration soumise')
    } catch (err) {
      toast.error('Erreur lors de la soumission')
    }
  }

  const handleValidate = async () => {
    if (!entity) return
    
    try {
      await submissionsApi.validate(entity, period)
      setSubmissionStatus(prev => ({ ...prev, validated: true }))
      toast.success('Déclaration validée - Accès détaillé ouvert')
    } catch (err) {
      toast.error('Erreur lors de la validation')
    }
  }

  const getReconciliationRate = () => {
    if (!result) return 0
    const total = result.summary.totalA + result.summary.totalB
    return total > 0 ? Math.round((result.summary.matched * 2 / total) * 100) : 0
  }

  const getCrossVisibilityStatus = () => {
    if (submissionStatus.submitted && submissionStatus.counterpartySubmitted) {
      return {
        status: 'visible',
        message: 'Synthèses visibles mutuellement',
        color: 'text-green-600'
      }
    }
    return {
      status: 'waiting',
      message: 'En attente de double soumission',
      color: 'text-orange-600'
    }
  }

  const visibility = getCrossVisibilityStatus()

  return (
    <div className="space-y-8">
      {/* Reconciliation Control Panel */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <GitCompare className="h-5 w-5 text-blue-600" />
            Processus de réconciliation bilatérale
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Entity Selection */}
          <div className="flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2 px-3 py-2 bg-blue-50 rounded-lg border border-blue-200">
                <Building2 className="h-4 w-4 text-blue-600" />
                <span className="font-medium text-blue-900">{entity || 'ENT_001'}</span>
              </div>
              
              <ArrowUpDown className="h-4 w-4 text-gray-400" />
              
              <select 
                value={counterparty}
                onChange={(e) => setCounterparty(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                {counterparties.map(cp => (
                  <option key={cp} value={cp}>{cp}</option>
                ))}
              </select>
            </div>
            
            <Button 
              onClick={handleReconcile}
              disabled={loading}
              className="flex items-center gap-2"
            >
              <Target className="h-4 w-4" />
              {loading ? 'Analyse en cours...' : 'Comparer'}
            </Button>
          </div>

          {/* Actions and Status */}
          <div className="flex flex-wrap items-center justify-between gap-4 p-4 bg-gray-50 rounded-lg">
            <div className="flex items-center gap-4">
              <Button
                onClick={handleSubmit}
                disabled={submissionStatus.submitted}
                variant="outline"
                className="flex items-center gap-2"
              >
                <CheckCircle className="h-4 w-4" />
                {submissionStatus.submitted ? 'Soumise' : 'Soumettre'}
              </Button>
              
              <Button
                onClick={handleValidate}
                disabled={!submissionStatus.submitted || submissionStatus.validated}
                variant="outline"
                className="flex items-center gap-2"
              >
                <Eye className="h-4 w-4" />
                {submissionStatus.validated ? 'Validée' : 'Valider'}
              </Button>
            </div>

            <div className="flex items-center gap-2">
              <div className={`flex items-center gap-2 text-sm ${visibility.color}`}>
                {visibility.status === 'visible' ? (
                  <Eye className="h-4 w-4" />
                ) : (
                  <EyeOff className="h-4 w-4" />
                )}
                {visibility.message}
              </div>
              {submissionStatus.validated && (
                <Badge className="bg-green-100 text-green-800 border-green-200">
                  Détail déverrouillé pour la contrepartie
                </Badge>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* View Selection */}
      <div className="flex items-center gap-2 p-1 bg-gray-100 rounded-lg w-fit">
        {[
          { key: 'globale', label: 'Vue Globale', icon: Target },
          { key: 'comptable', label: 'Vue Comptable', icon: Calculator },
          { key: 'detaillee', label: 'Vue Détaillée', icon: ArrowUpDown }
        ].map(({ key, label, icon: Icon }) => (
          <Button
            key={key}
            variant={view === key ? 'default' : 'ghost'}
            onClick={() => setView(key as ReconciliationView)}
            className="flex items-center gap-2"
          >
            <Icon className="h-4 w-4" />
            {label}
          </Button>
        ))}
      </div>

      {/* Results Display */}
      {result && (
        <div className="space-y-6">
          {/* Global Summary */}
          {view === 'globale' && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Target className="h-5 w-5 text-green-600" />
                  Écarts globaux
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid md:grid-cols-4 gap-4 mb-6">
                  <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                    <div className="text-2xl font-bold text-blue-900">{result.summary.matched}</div>
                    <div className="text-sm text-blue-700">Correspondances</div>
                  </div>
                  <div className="p-4 bg-orange-50 rounded-lg border border-orange-200">
                    <div className="text-2xl font-bold text-orange-900">{result.summary.unmatchedA}</div>
                    <div className="text-sm text-orange-700">Non lettrées A</div>
                  </div>
                  <div className="p-4 bg-red-50 rounded-lg border border-red-200">
                    <div className="text-2xl font-bold text-red-900">{result.summary.unmatchedB}</div>
                    <div className="text-sm text-red-700">Non lettrées B</div>
                  </div>
                  <div className="p-4 bg-green-50 rounded-lg border border-green-200">
                    <div className="text-2xl font-bold text-green-900">{getReconciliationRate()}%</div>
                    <div className="text-sm text-green-700">Taux de lettrage</div>
                  </div>
                </div>

                <div className="p-4 bg-gradient-to-r from-blue-50 to-green-50 rounded-lg border">
                  <h4 className="font-medium text-gray-900 mb-2">Résumé de la réconciliation</h4>
                  <p className="text-sm text-gray-700">
                    Sur un total de <strong>{result.summary.totalA + result.summary.totalB}</strong> opérations,{' '}
                    <strong>{result.summary.matched}</strong> correspondances ont été identifiées automatiquement.{' '}
                    {result.summary.unmatchedA + result.summary.unmatchedB > 0 && (
                      <>Il reste <strong>{result.summary.unmatchedA + result.summary.unmatchedB}</strong> écarts à analyser manuellement.</>
                    )}
                  </p>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Accounting View */}
          {view === 'comptable' && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Calculator className="h-5 w-5 text-purple-600" />
                  Réconciliation par compte
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {[
                    { compte: '701100', libelle: 'Ventes intragroupe', diffA: 120000, diffB: -45000, ecart: 165000 },
                    { compte: '401200', libelle: 'Fournisseurs intragroupe', diffA: -75000, diffB: 75000, ecart: 0 },
                    { compte: '467100', libelle: 'Comptes courants', diffA: 250000, diffB: -195000, ecart: 55000 }
                  ].map((item, idx) => (
                    <div key={idx} className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50">
                      <div>
                        <div className="font-medium text-gray-900">{item.compte}</div>
                        <div className="text-sm text-gray-600">{item.libelle}</div>
                      </div>
                      <div className="text-right">
                        <div className={`text-lg font-bold ${item.ecart === 0 ? 'text-green-600' : 'text-red-600'}`}>
                          {formatCurrency(Math.abs(item.ecart))}
                        </div>
                        <div className="text-sm text-gray-500">
                          A: {formatCurrency(item.diffA)} | B: {formatCurrency(item.diffB)}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {/* Detailed View */}
          {view === 'detaillee' && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ArrowUpDown className="h-5 w-5 text-indigo-600" />
                  Propositions d'appariement ligne à ligne
                </CardTitle>
              </CardHeader>
              <CardContent>
                {result.matches.length === 0 ? (
                  <div className="text-center py-8">
                    <AlertTriangle className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                    <p className="text-gray-600">Aucune correspondance automatique trouvée</p>
                  </div>
                ) : (
                  <div className="border rounded-lg overflow-hidden">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Référence A</TableHead>
                          <TableHead>Référence B</TableHead>
                          <TableHead>Montant A</TableHead>
                          <TableHead>Montant B</TableHead>
                          <TableHead>Écart</TableHead>
                          <TableHead>Statut</TableHead>
                          <TableHead>Actions</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {result.matches.map((match, idx) => {
                          const ecart = Math.abs(match.a.montantMAD - match.b.montantMAD)
                          
                          return (
                            <TableRow key={idx}>
                              <TableCell className="font-medium">{match.a.reference}</TableCell>
                              <TableCell className="font-medium">{match.b.reference}</TableCell>
                              <TableCell>{formatCurrency(match.a.montantMAD)}</TableCell>
                              <TableCell>{formatCurrency(match.b.montantMAD)}</TableCell>
                              <TableCell>
                                <span className={ecart === 0 ? 'text-green-600' : 'text-orange-600'}>
                                  {formatCurrency(ecart)}
                                </span>
                              </TableCell>
                              <TableCell>
                                <Badge 
                                  className={
                                    match.status === 'accepted' ? 'bg-green-100 text-green-800' :
                                    match.status === 'rejected' ? 'bg-red-100 text-red-800' :
                                    'bg-gray-100 text-gray-800'
                                  }
                                >
                                  {match.status === 'accepted' ? 'Accepté' :
                                   match.status === 'rejected' ? 'Refusé' : 'En attente'}
                                </Badge>
                              </TableCell>
                              <TableCell>
                                <div className="flex items-center gap-2">
                                  <Button size="sm" variant="outline" className="text-green-600">
                                    <CheckCircle className="h-4 w-4" />
                                  </Button>
                                  <Button size="sm" variant="outline" className="text-red-600">
                                    <XCircle className="h-4 w-4" />
                                  </Button>
                                  <Button size="sm" variant="outline">
                                    <MessageSquare className="h-4 w-4" />
                                  </Button>
                                </div>
                              </TableCell>
                            </TableRow>
                          )
                        })}
                      </TableBody>
                    </Table>
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* No Results State */}
      {!result && (
        <Card>
          <CardContent className="text-center py-12">
            <GitCompare className="h-16 w-16 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">Prêt pour la réconciliation</h3>
            <p className="text-gray-600 mb-6">
              Sélectionnez une contrepartie et lancez la comparaison pour identifier les correspondances et écarts.
            </p>
            <Button onClick={handleReconcile} disabled={loading} className="flex items-center gap-2 mx-auto">
              <Target className="h-4 w-4" />
              Démarrer la réconciliation
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  )
}