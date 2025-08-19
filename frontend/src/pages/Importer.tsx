import { useState, useRef, useEffect } from 'react'
import { 
  Upload, 
  Download, 
  AlertCircle, 
  CheckCircle, 
  Trash2, 
  Save, 
  Send,
  FileSpreadsheet,
  Eye,
  Edit,
  AlertTriangle
} from 'lucide-react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { PaginatedDataTable } from '@/components/ui/PaginatedDataTable'

import { useRows } from '@/hooks/useRows'
import { useAuth } from '@/store/auth'
import { submissionsApi, reconciliationApi, rowsApi } from '@/services/api'
import { formatCurrency, formatDate, getStatusColor, getStatusLabel } from '@/lib/utils'
import { ImportRow } from '@/mocks/handlers'

export default function Importer() {
  const { period, entity } = useAuth()
  const { rows, loading, error, importFile, deleteRow, fetchRows } = useRows({
    periode: period,
    entite: entity || undefined
  })
  
  const [importLoading, setImportLoading] = useState(false)
  const [deleteLoading, setDeleteLoading] = useState(false)
  const [reconciliationStarted, setReconciliationStarted] = useState(false)
  const [checkingReconciliation, setCheckingReconciliation] = useState(false)
  const [validationErrors, setValidationErrors] = useState<Array<{
    line: number
    field: string
    message: string
  }>>([])
  const [viewMode, setViewMode] = useState<'detail' | 'synthese'>('detail')
  const [submissionStatus, setSubmissionStatus] = useState({
    submitted: false,
    validated: false
  })
  
  const fileRef = useRef<HTMLInputElement>(null)

  // Check reconciliation status on component mount and when data changes
  useEffect(() => {
    checkReconciliationStatus()
  }, [entity, period, rows])

  // Check if reconciliation has been started (status === 'reconciliation')
  const checkReconciliationStatus = () => {
    if (!entity || rows.length === 0) {
      setReconciliationStarted(false)
      return
    }

    // Block if any operations have status 'reconciliation'
    const hasReconciledRows = rows.some(row => 
      row.status === 'reconciliation' 
    )

    setReconciliationStarted(hasReconciledRows)
    console.log('Reconciliation check:', { 
      hasReconciledRows, 
      rowsCount: rows.length,
      entity,
      period 
    })
  }

  // Calculate totals
  const totals = rows.reduce((acc, row) => {
    acc.mad += row.montantMAD
    acc.local += row.montantLocal
    return acc
  }, { mad: 0, local: 0 })

  // Validation function
  const validateRow = (row: ImportRow) => {
    const errors = []
    if (!row.reference) errors.push({ line: parseInt(row.id), field: 'reference', message: 'Référence obligatoire' })
    if (!/^\d{4}-\d{2}-\d{2}$/.test(row.date)) errors.push({ line: parseInt(row.id), field: 'date', message: 'Date au format AAAA-MM-JJ' })
    if (!/^[A-Z]{3}$/.test(row.devise)) errors.push({ line: parseInt(row.id), field: 'devise', message: 'Devise ISO 4217' })
    if (Math.abs(row.montantMAD - row.montantLocal * row.taux) > 1) {
      errors.push({ line: parseInt(row.id), field: 'montantMAD', message: 'Cohérence montant/taux/MAD' })
    }
    return errors
  }

  // Delete all current data for entity and period
  const handleDeleteAllData = async () => {
    if (!entity || reconciliationStarted) {
      toast.error('Impossible de supprimer les données - réconciliation en cours')
      return
    }

    const confirmed = confirm(
      `⚠️ ATTENTION !\n\nVoulez-vous vraiment supprimer TOUTES les données importées pour :\n• Entité: ${entity}\n• Période: ${period}\n\nCette action est IRRÉVERSIBLE !`
    )

    if (!confirmed) return

    try {
      setDeleteLoading(true)
      
      // Delete all rows for current entity and period
      for (const row of rows) {
        await deleteRow(row.id)
      }
      
      await fetchRows()
      toast.success('Toutes les données ont été supprimées avec succès')
      setValidationErrors([])
    } catch (error) {
      toast.error('Erreur lors de la suppression des données')
      console.error('Delete all data error:', error)
    } finally {
      setDeleteLoading(false)
    }
  }

  // Handle file import with existing data check
  const handleFileImport = async (file: File) => {
    if (!entity) {
      toast.error('Aucune entité sélectionnée')
      return
    }

    // Check if reconciliation has started
    if (reconciliationStarted) {
      toast.error('Import impossible - Réconciliation déjà entamée avec une ou plusieurs contreparties')
      return
    }

    // If data exists, ask for confirmation to delete
    if (rows.length > 0) {
      const confirmed = confirm(
        `⚠️ Des données existent déjà pour ${entity} - ${period}\n\n` +
        `Lignes actuelles: ${rows.length}\n` +
        `Montant total: ${formatCurrency(totals.mad)}\n\n` +
        `Pour importer de nouvelles données, les données actuelles doivent être supprimées.\n\n` +
        `Voulez-vous supprimer les données actuelles et importer le nouveau fichier ?`
      )

      if (!confirmed) return

      // Delete existing data first
      try {
        setDeleteLoading(true)
        for (const row of rows) {
          await deleteRow(row.id)
        }
        await fetchRows()
        setDeleteLoading(false)
        toast.success('Données précédentes supprimées')
      } catch (error) {
        setDeleteLoading(false)
        toast.error('Erreur lors de la suppression des données précédentes')
        console.error('Delete existing data error:', error)
        return
      }
    }

    // Proceed with import
    try {
      setImportLoading(true)
      const result = await importFile(file)
      
      if (result.errors?.length > 0) {
        setValidationErrors(result.errors)
        toast.error(`Import terminé avec ${result.errors.length} erreur(s)`)
      } else {
        toast.success(`${result.imported || result.stats?.operations_created || 0} ligne(s) importée(s) avec succès`)
        setValidationErrors([])
      }
      
      // Refresh data and reconciliation status
      await fetchRows()
    } catch (err) {
      toast.error('Erreur lors de l\'import du fichier')
      console.error('File import error:', err)
    } finally {
      setImportLoading(false)
    }
  }

  // Handle row deletion
  const handleDeleteRow = async (id: string) => {
    if (reconciliationStarted) {
      toast.error('Suppression impossible - Réconciliation en cours')
      return
    }

    try {
      await deleteRow(id)
      toast.success('Ligne supprimée')
      await fetchRows()
    } catch (err) {
      toast.error('Erreur lors de la suppression')
      console.error('Delete row error:', err)
    }
  }

  // Handle row edit (enhanced placeholder)
  const handleEditRow = (id: string) => {
    if (reconciliationStarted) {
      toast.error('Édition impossible - Réconciliation en cours')
      return
    }

    // Find the row to edit
    const rowToEdit = rows.find(row => row.id === id)
    if (!rowToEdit) {
      toast.error('Ligne non trouvée')
      return
    }

    console.log('Edit row:', { id, row: rowToEdit })
    // TODO: Implement edit functionality
    // This could open a modal or navigate to an edit page
    toast.info(`Édition de la ligne ${rowToEdit.reference} - Fonction à implémenter`)
  }

  // Submit declaration
  const handleSubmit = async () => {
    if (!entity) {
      toast.error('Aucune entité sélectionnée')
      return
    }
    
    if (rows.length === 0) {
      toast.error('Aucune donnée à soumettre')
      return
    }

    if (validationErrors.length > 0) {
      toast.error('Veuillez corriger les erreurs avant de soumettre')
      return
    }
    
    try {
      await submissionsApi.submit(entity, period)
      setSubmissionStatus(prev => ({ ...prev, submitted: true }))
      toast.success('Déclaration soumise avec succès')
      await fetchRows()
    } catch (err) {
      toast.error('Erreur lors de la soumission')
      console.error('Submit error:', err)
    }
  }

  // Validate declaration
  const handleValidate = async () => {
    if (!entity) {
      toast.error('Aucune entité sélectionnée')
      return
    }
    
    try {
      await submissionsApi.validate(entity, period)
      setSubmissionStatus(prev => ({ ...prev, validated: true }))
      toast.success('Déclaration validée - Accès détaillé ouvert pour la contrepartie')
      await fetchRows()
    } catch (err) {
      toast.error('Erreur lors de la validation')
      console.error('Validate error:', err)
    }
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-32 bg-gray-200 animate-pulse rounded-xl" />
        <div className="h-96 bg-gray-200 animate-pulse rounded-xl" />
      </div>
    )
  }

  return (
    <div className="space-y-8">
      {/* Import Section */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Upload className="h-5 w-5 text-blue-600" />
            Import de fichiers
            {reconciliationStarted && (
              <Badge className="ml-auto bg-red-100 text-red-800">
                Réconciliation en cours
              </Badge>
            )}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between p-2">
            <div className="flex flex-wrap items-center gap-4">
              <div className="text-sm">
                <span className="font-medium text-blue-900">Période:</span>
                <span className="ml-2 text-blue-700">{period}</span>
              </div>
              {entity && (
                <>
                  <div className="w-1 h-1 bg-blue-400 rounded-full" />
                  <div className="text-sm">
                    <span className="font-medium text-blue-900">Entité:</span>
                    <span className="ml-2 text-blue-700">{entity}</span>
                  </div>
                </>
              )}
              <div className="w-1 h-1 bg-blue-400 rounded-full" />
              <div className="text-sm">
                <span className="font-medium text-blue-900">Cut-off:</span>
                <span className="ml-2 text-blue-700">{new Date(new Date().getFullYear(), new Date().getMonth() + 1, 0).getDate()}/{String(new Date().getMonth() + 1).padStart(2, '0')}</span>
              </div>
              {reconciliationStarted && (
                <>
                  <div className="w-1 h-1 bg-red-400 rounded-full" />
                  <div className="text-sm">
                    <span className="font-medium text-red-900">Statut:</span>
                    <span className="ml-2 text-red-700">Réconciliation entamée</span>
                  </div>
                </>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <input
                ref={fileRef}
                type="file"
                accept=".csv,.xlsx,.xls"
                onChange={(e) => e.target.files && handleFileImport(e.target.files[0])}
                className="hidden"
              />
              
              <Button
                onClick={() => fileRef.current?.click()}
                disabled={importLoading || deleteLoading || reconciliationStarted || checkingReconciliation}
                className="flex items-center gap-2"
                title={reconciliationStarted ? "Import impossible - Réconciliation en cours" : "Importer un fichier CSV/XLSX"}
              >
                <Upload className="h-4 w-4" />
                {importLoading ? 'Import en cours...' : 'Importer CSV/XLSX'}
              </Button>

              {rows.length > 0 && (
                <Button
                  variant="destructive"
                  onClick={handleDeleteAllData}
                  disabled={deleteLoading || reconciliationStarted || checkingReconciliation}
                  className="flex items-center gap-2"
                  title={reconciliationStarted ? "Suppression impossible - Réconciliation en cours" : "Supprimer toutes les données actuelles"}
                >
                  <Trash2 className="h-4 w-4" />
                  {deleteLoading ? 'Suppression...' : 'Supprimer tout'}
                </Button>
              )}
              
              <Button variant="outline" className="flex items-center gap-2">
                <Download className="h-4 w-4" />
                Télécharger gabarit
              </Button>
            </div>
          </div>

          {/* Reconciliation Status Warning */}
          {reconciliationStarted && (
            <div className="flex items-center gap-3 p-4 bg-red-50 border border-red-200 rounded-lg">
              <AlertTriangle className="h-5 w-5 text-red-600" />
              <div className="text-sm text-red-800">
                <span className="font-medium">Réconciliation en cours</span>
                <span className="ml-2">- L'import, l'édition et la suppression de données sont désactivés</span>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Validation Errors */}
      {validationErrors.length > 0 && (
        <Card className="border-red-200 bg-red-50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-red-800">
              <AlertCircle className="h-5 w-5" />
              Erreurs détectées ({validationErrors.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2 max-h-40 overflow-y-auto">
              {validationErrors.slice(0, 10).map((error, idx) => (
                <div key={idx} className="text-sm text-red-700">
                  <span className="font-medium">Ligne {error.line}:</span>
                  <span className="ml-2">{error.field} — {error.message}</span>
                </div>
              ))}
              {validationErrors.length > 10 && (
                <div className="text-xs text-red-600">
                  +{validationErrors.length - 10} autres erreurs...
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Data Overview */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Eye className="h-5 w-5 text-green-600" />
              Données importées ({rows.length} lignes)
            </CardTitle>
            
            <div className="flex items-center gap-3">
              {/* View Toggle */}
              <div className="flex items-center border rounded-lg p-1">
                <Button
                  variant={viewMode === 'detail' ? 'default' : 'ghost'}
                  size="sm"
                  onClick={() => setViewMode('detail')}
                  className="h-8"
                >
                  Détail
                </Button>
                <Button
                  variant={viewMode === 'synthese' ? 'default' : 'ghost'}
                  size="sm"
                  onClick={() => setViewMode('synthese')}
                  className="h-8"
                >
                  Synthèse
                </Button>
              </div>

              {/* Action Buttons */}
              <Button 
                onClick={handleSubmit}
                disabled={submissionStatus.submitted || validationErrors.length > 0 || rows.length === 0}
                className="flex items-center gap-2"
                title={
                  rows.length === 0 ? "Aucune donnée à soumettre" :
                  validationErrors.length > 0 ? "Corriger les erreurs avant soumission" :
                  submissionStatus.submitted ? "Déjà soumis" : "Soumettre la déclaration"
                }
              >
                <Send className="h-4 w-4" />
                Soumettre
              </Button>
              
              <Button
                variant="secondary"
                onClick={handleValidate}
                disabled={!submissionStatus.submitted || submissionStatus.validated}
                className="flex items-center gap-2"
                title={
                  !submissionStatus.submitted ? "Soumission requise avant validation" :
                  submissionStatus.validated ? "Déjà validé" : "Valider la déclaration"
                }
              >
                <CheckCircle className="h-4 w-4" />
                Valider
              </Button>
            </div>
          </div>
        </CardHeader>
        
        <CardContent>
          {/* Summary Stats */}
          {viewMode === 'synthese' && (          
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
              <div className="p-4 bg-gray-50 rounded-lg">
                <div className="text-2xl font-bold text-gray-900">{rows.length}</div>
                <div className="text-sm text-gray-600">Lignes totales</div>
              </div>
              <div className="p-4 bg-gray-50 rounded-lg">
                <div className="text-2xl font-bold text-green-600">{formatCurrency(totals.mad)}</div>
                <div className="text-sm text-gray-600">Montant MAD</div>
              </div>
              <div className="p-4 bg-gray-50 rounded-lg">
                <div className="text-2xl font-bold text-blue-600">
                  {rows.filter(r => r.status === 'reconciliation').length}
                </div>
                <div className="text-sm text-gray-600">En réconciliation</div>
              </div>
              <div className="p-4 bg-gray-50 rounded-lg">
                <div className="text-2xl font-bold text-orange-600">{validationErrors.length}</div>
                <div className="text-sm text-gray-600">Erreurs actives</div>
              </div>
            </div>
          )}

          {/* Data Table - Only show in detail mode */}
          {viewMode === 'detail' && (
            rows.length === 0 ? (
              <div className="text-center py-12">
                <FileSpreadsheet className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-600 mb-2">Aucune donnée importée</p>
                <p className="text-sm text-gray-500">Importez un fichier CSV ou Excel pour commencer</p>
              </div>
            ) : (
              <PaginatedDataTable
                data={rows}
                onEdit={handleEditRow}
                onDelete={handleDeleteRow}
                reconciliationStarted={reconciliationStarted}
              />
            )
          )}
        </CardContent>
      </Card>
    </div>
  )
}


// import { useState, useRef, useEffect } from 'react'
// import { 
//   Upload, 
//   Download, 
//   AlertCircle, 
//   CheckCircle, 
//   Trash2, 
//   Save, 
//   Send,
//   FileSpreadsheet,
//   Eye,
//   Edit,
//   AlertTriangle
// } from 'lucide-react'
// import { toast } from 'sonner'

// import { Button } from '@/components/ui/Button'
// import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
// import { Badge } from '@/components/ui/Badge'
// import { PaginatedDataTable } from '@/components/ui/PaginatedDataTable'

// import { useRows } from '@/hooks/useRows'
// import { useAuth } from '@/store/auth'
// import { submissionsApi, reconciliationApi, rowsApi } from '@/services/api'
// import { formatCurrency, formatDate, getStatusColor, getStatusLabel } from '@/lib/utils'
// import { ImportRow } from '@/mocks/handlers'

// export default function Importer() {
//   const { period, entity } = useAuth()
//   const { rows, loading, error, importFile, deleteRow, fetchRows } = useRows({
//     periode: period,
//     entite: entity || undefined
//   })
  
//   const [importLoading, setImportLoading] = useState(false)
//   const [deleteLoading, setDeleteLoading] = useState(false)
//   const [reconciliationStarted, setReconciliationStarted] = useState(false)
//   const [checkingReconciliation, setCheckingReconciliation] = useState(false)
//   const [validationErrors, setValidationErrors] = useState<Array<{
//     line: number
//     field: string
//     message: string
//   }>>([])
//   const [viewMode, setViewMode] = useState<'detail' | 'synthese'>('detail')
//   const [submissionStatus, setSubmissionStatus] = useState({
//     submitted: false,
//     validated: false
//   })
  
//   const fileRef = useRef<HTMLInputElement>(null)

//   // Check reconciliation status on component mount and when data changes
//   useEffect(() => {
//     checkReconciliationStatus()
//   }, [entity, period, rows])

//   // Check if reconciliation has been FINALIZED (not just started)
//   const checkReconciliationStatus = () => {
//     if (!entity || rows.length === 0) {
//       setReconciliationStarted(false)
//       return
//     }

//     // Only block if operations are actually reconciled/validated
//     // Not just because reconciliation endpoint returns data
//     const hasReconciledRows = rows.some(row => 
//       row.status === 'reconciliation' 
//     )

//     setReconciliationStarted(hasReconciledRows)
//     console.log('Reconciliation check:', { hasReconciledRows, rowsCount: rows.length })
//   }

//   // Calculate totals
//   const totals = rows.reduce((acc, row) => {
//     acc.mad += row.montantMAD
//     acc.local += row.montantLocal
//     return acc
//   }, { mad: 0, local: 0 })

//   // Validation function
//   const validateRow = (row: ImportRow) => {
//     const errors = []
//     if (!row.reference) errors.push({ line: parseInt(row.id), field: 'reference', message: 'Référence obligatoire' })
//     if (!/^\d{4}-\d{2}-\d{2}$/.test(row.date)) errors.push({ line: parseInt(row.id), field: 'date', message: 'Date au format AAAA-MM-JJ' })
//     if (!/^[A-Z]{3}$/.test(row.devise)) errors.push({ line: parseInt(row.id), field: 'devise', message: 'Devise ISO 4217' })
//     if (Math.abs(row.montantMAD - row.montantLocal * row.taux) > 1) {
//       errors.push({ line: parseInt(row.id), field: 'montantMAD', message: 'Cohérence montant/taux/MAD' })
//     }
//     return errors
//   }

//   // Delete all current data for entity and period
//   const handleDeleteAllData = async () => {
//     if (!entity || reconciliationStarted) {
//       toast.error('Impossible de supprimer les données - réconciliation en cours')
//       return
//     }

//     const confirmed = confirm(
//       `⚠️ ATTENTION !\n\nVoulez-vous vraiment supprimer TOUTES les données importées pour :\n• Entité: ${entity}\n• Période: ${period}\n\nCette action est IRRÉVERSIBLE !`
//     )

//     if (!confirmed) return

//     try {
//       setDeleteLoading(true)
      
//       // Delete all rows for current entity and period
//       for (const row of rows) {
//         await deleteRow(row.id)
//       }
      
//       await fetchRows()
//       toast.success('Toutes les données ont été supprimées avec succès')
//       setValidationErrors([])
//     } catch (error) {
//       toast.error('Erreur lors de la suppression des données')
//     } finally {
//       setDeleteLoading(false)
//     }
//   }

//   // Handle file import with existing data check
//   const handleFileImport = async (file: File) => {
//     if (!entity) return

//     // Check if reconciliation has started
//     if (reconciliationStarted) {
//       toast.error('Import impossible - Réconciliation déjà entamée avec une ou plusieurs contreparties')
//       return
//     }

//     // If data exists, ask for confirmation to delete
//     if (rows.length > 0) {
//       const confirmed = confirm(
//         `⚠️ Des données existent déjà pour ${entity} - ${period}\n\n` +
//         `Lignes actuelles: ${rows.length}\n` +
//         `Montant total: ${formatCurrency(totals.mad)}\n\n` +
//         `Pour importer de nouvelles données, les données actuelles doivent être supprimées.\n\n` +
//         `Voulez-vous supprimer les données actuelles et importer le nouveau fichier ?`
//       )

//       if (!confirmed) return

//       // Delete existing data first
//       try {
//         setDeleteLoading(true)
//         for (const row of rows) {
//           await deleteRow(row.id)
//         }
//         await fetchRows()
//         setDeleteLoading(false)
//         toast.success('Données précédentes supprimées')
//       } catch (error) {
//         setDeleteLoading(false)
//         toast.error('Erreur lors de la suppression des données précédentes')
//         return
//       }
//     }

//     // Proceed with import
//     try {
//       setImportLoading(true)
//       const result = await importFile(file)
      
//       if (result.errors?.length > 0) {
//         setValidationErrors(result.errors)
//         toast.error(`Import terminé avec ${result.errors.length} erreur(s)`)
//       } else {
//         toast.success(`${result.imported || result.stats?.operations_created || 0} ligne(s) importée(s) avec succès`)
//         setValidationErrors([])
//       }
      
//       // Refresh reconciliation status
//       await checkReconciliationStatus()
//     } catch (err) {
//       toast.error('Erreur lors de l\'import du fichier')
//     } finally {
//       setImportLoading(false)
//     }
//   }

//   // Handle row deletion
//   const handleDeleteRow = async (id: string) => {
//     if (reconciliationStarted) {
//       toast.error('Suppression impossible - Réconciliation en cours')
//       return
//     }

//     try {
//       await deleteRow(id)
//       toast.success('Ligne supprimée')
//       await checkReconciliationStatus()
//     } catch (err) {
//       toast.error('Erreur lors de la suppression')
//     }
//   }

//   // Handle row edit (placeholder)
//   const handleEditRow = (id: string) => {
//     console.log('Edit row:', id)
//     // TODO: Implement edit functionality
//     toast.info('Fonction d\'édition à implémenter')
//   }

//   // Submit declaration
//   const handleSubmit = async () => {
//     if (!entity) return
    
//     try {
//       await submissionsApi.submit(entity, period)
//       setSubmissionStatus(prev => ({ ...prev, submitted: true }))
//       toast.success('Déclaration soumise avec succès')
//       await fetchRows()
//     } catch (err) {
//       toast.error('Erreur lors de la soumission')
//     }
//   }

//   // Validate declaration
//   const handleValidate = async () => {
//     if (!entity) return
    
//     try {
//       await submissionsApi.validate(entity, period)
//       setSubmissionStatus(prev => ({ ...prev, validated: true }))
//       toast.success('Déclaration validée - Accès détaillé ouvert pour la contrepartie')
//       await fetchRows()
//     } catch (err) {
//       toast.error('Erreur lors de la validation')
//     }
//   }

//   if (loading) {
//     return (
//       <div className="space-y-6">
//         <div className="h-32 bg-gray-200 animate-pulse rounded-xl" />
//         <div className="h-96 bg-gray-200 animate-pulse rounded-xl" />
//       </div>
//     )
//   }

//   return (
//     <div className="space-y-8">
//       {/* Import Section */}
//       <Card>
//         <CardContent className="space-y-4">
//           <div className="flex items-center justify-between p-2">
//             <div className="flex flex-wrap items-center gap-4">
//               <div className="text-sm">
//                 <span className="font-medium text-blue-900">Période:</span>
//                 <span className="ml-2 text-blue-700">{period}</span>
//               </div>
//               {entity && (
//                 <>
//                   <div className="w-1 h-1 bg-blue-400 rounded-full" />
//                   <div className="text-sm">
//                     <span className="font-medium text-blue-900">Entité:</span>
//                     <span className="ml-2 text-blue-700">{entity}</span>
//                   </div>
//                 </>
//               )}
//               <div className="w-1 h-1 bg-blue-400 rounded-full" />
//               <div className="text-sm">
//                 <span className="font-medium text-blue-900">Cut-off:</span>
//                 <span className="ml-2 text-blue-700">{new Date(new Date().getFullYear(), new Date().getMonth() + 1, 0).getDate()}/{String(new Date().getMonth() + 1).padStart(2, '0')}</span>
//               </div>
//               {reconciliationStarted && (
//                 <>
//                   <div className="w-1 h-1 bg-red-400 rounded-full" />
//                   <div className="text-sm">
//                     <span className="font-medium text-red-900">Statut:</span>
//                     <span className="ml-2 text-red-700">Réconciliation entamée</span>
//                   </div>
//                 </>
//               )}
//             </div>
//             <div className="flex flex-wrap items-center gap-4">
//               <input
//                 ref={fileRef}
//                 type="file"
//                 accept=".csv,.xlsx,.xls"
//                 onChange={(e) => e.target.files && handleFileImport(e.target.files[0])}
//                 className="hidden"
//               />
              
//               <Button
//                 onClick={() => fileRef.current?.click()}
//                 disabled={importLoading || deleteLoading || reconciliationStarted || checkingReconciliation}
//                 className="flex items-center gap-2"
//                 title={reconciliationStarted ? "Import impossible - Réconciliation en cours" : "Importer un fichier CSV/XLSX"}
//               >
//                 <Upload className="h-4 w-4" />
//                 {importLoading ? 'Import en cours...' : 'Importer CSV/XLSX'}
//               </Button>

//               {rows.length > 0 && (
//                 <Button
//                   variant="destructive"
//                   onClick={handleDeleteAllData}
//                   disabled={deleteLoading || reconciliationStarted || checkingReconciliation}
//                   className="flex items-center gap-2"
//                   title={reconciliationStarted ? "Suppression impossible - Réconciliation en cours" : "Supprimer toutes les données actuelles"}
//                 >
//                   <Trash2 className="h-4 w-4" />
//                   {deleteLoading ? 'Suppression...' : 'Supprimer tout'}
//                 </Button>
//               )}
              
//               <Button variant="outline" className="flex items-center gap-2">
//                 <Download className="h-4 w-4" />
//                 Télécharger gabarit
//               </Button>
//             </div>
//           </div>

//           {/* Reconciliation Status Warning */}
//           {reconciliationStarted && (
//             <div className="flex items-center gap-3 p-4 bg-red-50 border border-red-200 rounded-lg">
//               <AlertTriangle className="h-5 w-5 text-red-600" />
//               <div className="text-sm text-red-800">
//                 <span className="font-medium">Réconciliation en cours</span>
//                 <span className="ml-2">- L'import et la suppression de données sont désactivés</span>
//               </div>
//             </div>
//           )}
//         </CardContent>
//       </Card>

//       {/* Validation Errors */}
//       {validationErrors.length > 0 && (
//         <Card className="border-red-200 bg-red-50">
//           <CardHeader>
//             <CardTitle className="flex items-center gap-2 text-red-800">
//               <AlertCircle className="h-5 w-5" />
//               Erreurs détectées ({validationErrors.length})
//             </CardTitle>
//           </CardHeader>
//           <CardContent>
//             <div className="space-y-2 max-h-40 overflow-y-auto">
//               {validationErrors.slice(0, 10).map((error, idx) => (
//                 <div key={idx} className="text-sm text-red-700">
//                   <span className="font-medium">Ligne {error.line}:</span>
//                   <span className="ml-2">{error.field} — {error.message}</span>
//                 </div>
//               ))}
//               {validationErrors.length > 10 && (
//                 <div className="text-xs text-red-600">
//                   +{validationErrors.length - 10} autres erreurs...
//                 </div>
//               )}
//             </div>
//           </CardContent>
//         </Card>
//       )}

//       {/* Data Overview */}
//       <Card>
//         <CardHeader>
//           <div className="flex items-center justify-between">
//             <CardTitle className="flex items-center gap-2">
//               <Eye className="h-5 w-5 text-green-600" />
//               Données importées
//             </CardTitle>
            
//             <div className="flex items-center gap-3">
//               {/* View Toggle */}
//               <div className="flex items-center border rounded-lg p-1">
//                 <Button
//                   variant={viewMode === 'detail' ? 'default' : 'ghost'}
//                   size="sm"
//                   onClick={() => setViewMode('detail')}
//                   className="h-8"
//                 >
//                   Détail
//                 </Button>
//                 <Button
//                   variant={viewMode === 'synthese' ? 'default' : 'ghost'}
//                   size="sm"
//                   onClick={() => setViewMode('synthese')}
//                   className="h-8"
//                 >
//                   Synthèse
//                 </Button>
//               </div>

//               {/* Action Buttons */}
//               <Button 
//                 onClick={handleSubmit}
//                 disabled={submissionStatus.submitted || validationErrors.length > 0}
//                 className="flex items-center gap-2"
//               >
//                 <Send className="h-4 w-4" />
//                 Soumettre
//               </Button>
              
//               <Button
//                 variant="secondary"
//                 onClick={handleValidate}
//                 disabled={!submissionStatus.submitted || submissionStatus.validated}
//                 className="flex items-center gap-2"
//               >
//                 <CheckCircle className="h-4 w-4" />
//                 Valider
//               </Button>
//             </div>
//           </div>
//         </CardHeader>
        
//         <CardContent>
//           {/* Summary Stats */}
//           {viewMode !== 'detail' && (          
//             <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
//               <div className="p-4 bg-gray-50 rounded-lg">
//                 <div className="text-2xl font-bold text-gray-900">{rows.length}</div>
//                 <div className="text-sm text-gray-600">Lignes totales</div>
//               </div>
//               <div className="p-4 bg-gray-50 rounded-lg">
//                 <div className="text-2xl font-bold text-green-600">{formatCurrency(totals.mad)}</div>
//                 <div className="text-sm text-gray-600">Montant MAD</div>
//               </div>
//               <div className="p-4 bg-gray-50 rounded-lg">
//                 <div className="text-2xl font-bold text-blue-600">
//                   {rows.filter(r => r.status === 'reconciliation').length}
//                 </div>
//                 <div className="text-sm text-gray-600">En réconciliation</div>
//               </div>
//               <div className="p-4 bg-gray-50 rounded-lg">
//                 <div className="text-2xl font-bold text-orange-600">{validationErrors.length}</div>
//                 <div className="text-sm text-gray-600">Erreurs actives</div>
//               </div>
//             </div>
//           )}

//           {/* Data Table - Only show in detail mode */}
//           {viewMode === 'detail' && (
//             rows.length === 0 ? (
//               <div className="text-center py-12">
//                 <FileSpreadsheet className="h-12 w-12 text-gray-400 mx-auto mb-4" />
//                 <p className="text-gray-600 mb-2">Aucune donnée importée</p>
//                 <p className="text-sm text-gray-500">Importez un fichier CSV ou Excel pour commencer</p>
//               </div>
//             ) : (
//               <PaginatedDataTable
//                 data={rows}
//                 onEdit={handleEditRow}
//                 onDelete={handleDeleteRow}
//                 reconciliationStarted={reconciliationStarted}
//               />
//             )
//           )}
//         </CardContent>
//       </Card>
//     </div>
//   )
// }