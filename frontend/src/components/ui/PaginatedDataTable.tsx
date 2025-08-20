// /app/frontend/src/components/ui/PaginatedDataTable.tsx
import { useState } from 'react'
import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight, Edit, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/Table'
import { formatCurrency, formatDate, getStatusColor, getStatusLabel } from '@/lib/utils'

interface PaginatedDataTableProps {
  data: any[]
  onEdit?: (id: string) => void
  onDelete?: (id: string) => void
  reconciliationStarted?: boolean
}

export function PaginatedDataTable({ 
  data, 
  onEdit, 
  onDelete, 
  reconciliationStarted = false 
}: PaginatedDataTableProps) {
  const [currentPage, setCurrentPage] = useState(1)
  const [itemsPerPage, setItemsPerPage] = useState(10)

  // Pagination logic
  const totalPages = Math.ceil(data.length / itemsPerPage)
  const startIndex = (currentPage - 1) * itemsPerPage
  const endIndex = startIndex + itemsPerPage
  const currentData = data.slice(startIndex, endIndex)

  // Pagination controls
  const goToFirstPage = () => setCurrentPage(1)
  const goToLastPage = () => setCurrentPage(totalPages)
  const goToPreviousPage = () => setCurrentPage(prev => Math.max(prev - 1, 1))
  const goToNextPage = () => setCurrentPage(prev => Math.min(prev + 1, totalPages))

  // Handle items per page change
  const handleItemsPerPageChange = (newItemsPerPage: number) => {
    setItemsPerPage(newItemsPerPage)
    setCurrentPage(1) // Reset to first page
  }

  return (
    <div className="space-y-4">
      {/* Table */}
      <div className="border rounded-lg overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Statut</TableHead>
              <TableHead>Référence</TableHead>
              <TableHead>Entité</TableHead>
              <TableHead>Contrepartie</TableHead>
              <TableHead>Date</TableHead>
              <TableHead>Nature</TableHead>
              <TableHead>Devise</TableHead>
              <TableHead>Montant Local</TableHead>
              <TableHead>Montant MAD</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {currentData.map((row) => (
              <TableRow key={row.id} className="hover:bg-gray-50">
                <TableCell>
                  <Badge className={getStatusColor(row.status)}>
                    {getStatusLabel(row.status)}
                  </Badge>
                </TableCell>
                <TableCell className="font-medium">{row.reference}</TableCell>
                <TableCell>{row.entite}</TableCell>
                <TableCell>{row.contrepartie}</TableCell>
                <TableCell>{formatDate(row.date)}</TableCell>
                <TableCell>{row.nature}</TableCell>
                <TableCell>{row.devise}</TableCell>
                <TableCell>{row.montantLocal.toLocaleString()}</TableCell>
                <TableCell className="font-medium">{formatCurrency(row.montantMAD)}</TableCell>
                <TableCell>
                  <div className="flex items-center gap-2">
                    <Button 
                      variant="ghost" 
                      size="icon" 
                      className="h-8 w-8"
                      onClick={() => onEdit?.(row.id)}
                      disabled={reconciliationStarted}
                      title={reconciliationStarted ? "Édition impossible - Réconciliation en cours" : "Éditer cette ligne"}
                    >
                      <Edit className="h-4 w-4" />
                    </Button>
                    <Button 
                      variant="ghost" 
                      size="icon" 
                      className="h-8 w-8 text-red-600 hover:text-red-700"
                      onClick={() => onDelete?.(row.id)}
                      disabled={reconciliationStarted}
                      title={reconciliationStarted ? "Suppression impossible - Réconciliation en cours" : "Supprimer cette ligne"}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {/* Pagination Controls */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          {/* Items per page selector */}
          <div className="flex items-center gap-2">
            <span className="text-sm text-gray-600">Lignes par page:</span>
            <div className="flex items-center border rounded-md">
              {[10, 25, 50, 100].map((size) => (
                <Button
                  key={size}
                  variant={itemsPerPage === size ? "default" : "ghost"}
                  size="sm"
                  className="h-8 px-3"
                  onClick={() => handleItemsPerPageChange(size)}
                >
                  {size}
                </Button>
              ))}
            </div>
          </div>

          {/* Results info */}
          <div className="text-sm text-gray-600">
            Affichage de {startIndex + 1} à {Math.min(endIndex, data.length)} sur {data.length} résultats
          </div>
        </div>

        {/* Page navigation */}
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={goToFirstPage}
            disabled={currentPage === 1}
            className="h-8 w-8 p-0"
          >
            <ChevronsLeft className="h-4 w-4" />
          </Button>
          
          <Button
            variant="outline"
            size="sm"
            onClick={goToPreviousPage}
            disabled={currentPage === 1}
            className="h-8 w-8 p-0"
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>

          <div className="flex items-center gap-1">
            <span className="text-sm text-gray-600">Page</span>
            <span className="font-medium">{currentPage}</span>
            <span className="text-sm text-gray-600">sur {totalPages || 1}</span>
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={goToNextPage}
            disabled={currentPage === totalPages || totalPages === 0}
            className="h-8 w-8 p-0"
          >
            <ChevronRight className="h-4 w-4" />
          </Button>

          <Button
            variant="outline"
            size="sm"
            onClick={goToLastPage}
            disabled={currentPage === totalPages || totalPages === 0}
            className="h-8 w-8 p-0"
          >
            <ChevronsRight className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  )
}


// // /app/frontend/src/components/ui/PaginatedDataTable.tsx
// import { useState } from 'react'
// import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight, Edit, Trash2 } from 'lucide-react'
// import { Button } from '@/components/ui/Button'
// import { Badge } from '@/components/ui/Badge'
// import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/Table'
// import { formatCurrency, formatDate, getStatusColor, getStatusLabel } from '@/lib/utils'

// interface PaginatedDataTableProps {
//   data: any[]
//   onEdit?: (id: string) => void
//   onDelete?: (id: string) => void
//   reconciliationStarted?: boolean
// }

// export function PaginatedDataTable({ 
//   data, 
//   onEdit, 
//   onDelete, 
//   reconciliationStarted = false 
// }: PaginatedDataTableProps) {
//   const [currentPage, setCurrentPage] = useState(1)
//   const [itemsPerPage, setItemsPerPage] = useState(10)

//   // Pagination logic
//   const totalPages = Math.ceil(data.length / itemsPerPage)
//   const startIndex = (currentPage - 1) * itemsPerPage
//   const endIndex = startIndex + itemsPerPage
//   const currentData = data.slice(startIndex, endIndex)

//   // Pagination controls
//   const goToFirstPage = () => setCurrentPage(1)
//   const goToLastPage = () => setCurrentPage(totalPages)
//   const goToPreviousPage = () => setCurrentPage(prev => Math.max(prev - 1, 1))
//   const goToNextPage = () => setCurrentPage(prev => Math.min(prev + 1, totalPages))

//   // Handle items per page change
//   const handleItemsPerPageChange = (newItemsPerPage: number) => {
//     setItemsPerPage(newItemsPerPage)
//     setCurrentPage(1) // Reset to first page
//   }

//   return (
//     <div className="space-y-4">
//       {/* Table */}
//       <div className="border rounded-lg overflow-hidden">
//         <Table>
//           <TableHeader>
//             <TableRow>
//               <TableHead>Statut</TableHead>
//               <TableHead>Référence</TableHead>
//               <TableHead>Entité</TableHead>
//               <TableHead>Contrepartie</TableHead>
//               <TableHead>Date</TableHead>
//               <TableHead>Nature</TableHead>
//               <TableHead>Devise</TableHead>
//               <TableHead>Montant Local</TableHead>
//               <TableHead>Montant MAD</TableHead>
//               <TableHead>Actions</TableHead>
//             </TableRow>
//           </TableHeader>
//           <TableBody>
//             {currentData.map((row) => (
//               <TableRow key={row.id} className="hover:bg-gray-50">
//                 <TableCell>
//                   <Badge className={getStatusColor(row.status)}>
//                     {getStatusLabel(row.status)}
//                   </Badge>
//                 </TableCell>
//                 <TableCell className="font-medium">{row.reference}</TableCell>
//                 <TableCell>{row.entite}</TableCell>
//                 <TableCell>{row.contrepartie}</TableCell>
//                 <TableCell>{formatDate(row.date)}</TableCell>
//                 <TableCell>{row.nature}</TableCell>
//                 <TableCell>{row.devise}</TableCell>
//                 <TableCell>{row.montantLocal.toLocaleString()}</TableCell>
//                 <TableCell className="font-medium">{formatCurrency(row.montantMAD)}</TableCell>
//                 <TableCell>
//                   <div className="flex items-center gap-2">
//                     <Button 
//                       variant="ghost" 
//                       size="icon" 
//                       className="h-8 w-8"
//                       onClick={() => onEdit?.(row.id)}
//                     >
//                       <Edit className="h-4 w-4" />
//                     </Button>
//                     <Button 
//                       variant="ghost" 
//                       size="icon" 
//                       className="h-8 w-8 text-red-600 hover:text-red-700"
//                       onClick={() => onDelete?.(row.id)}
//                       disabled={reconciliationStarted}
//                       title={reconciliationStarted ? "Suppression impossible - Réconciliation en cours" : "Supprimer cette ligne"}
//                     >
//                       <Trash2 className="h-4 w-4" />
//                     </Button>
//                   </div>
//                 </TableCell>
//               </TableRow>
//             ))}
//           </TableBody>
//         </Table>
//       </div>

//       {/* Pagination Controls */}
//       <div className="flex items-center justify-between">
//         <div className="flex items-center gap-4">
//           {/* Items per page selector */}
//           <div className="flex items-center gap-2">
//             <span className="text-sm text-gray-600">Lignes par page:</span>
//             <div className="flex items-center border rounded-md">
//               {[10, 25, 50, 100].map((size) => (
//                 <Button
//                   key={size}
//                   variant={itemsPerPage === size ? "default" : "ghost"}
//                   size="sm"
//                   className="h-8 px-3"
//                   onClick={() => handleItemsPerPageChange(size)}
//                 >
//                   {size}
//                 </Button>
//               ))}
//             </div>
//           </div>

//           {/* Results info */}
//           <div className="text-sm text-gray-600">
//             Affichage de {startIndex + 1} à {Math.min(endIndex, data.length)} sur {data.length} résultats
//           </div>
//         </div>

//         {/* Page navigation */}
//         <div className="flex items-center gap-2">
//           <Button
//             variant="outline"
//             size="sm"
//             onClick={goToFirstPage}
//             disabled={currentPage === 1}
//             className="h-8 w-8 p-0"
//           >
//             <ChevronsLeft className="h-4 w-4" />
//           </Button>
          
//           <Button
//             variant="outline"
//             size="sm"
//             onClick={goToPreviousPage}
//             disabled={currentPage === 1}
//             className="h-8 w-8 p-0"
//           >
//             <ChevronLeft className="h-4 w-4" />
//           </Button>

//           <div className="flex items-center gap-1">
//             <span className="text-sm text-gray-600">Page</span>
//             <span className="font-medium">{currentPage}</span>
//             <span className="text-sm text-gray-600">sur {totalPages}</span>
//           </div>

//           <Button
//             variant="outline"
//             size="sm"
//             onClick={goToNextPage}
//             disabled={currentPage === totalPages}
//             className="h-8 w-8 p-0"
//           >
//             <ChevronRight className="h-4 w-4" />
//           </Button>

//           <Button
//             variant="outline"
//             size="sm"
//             onClick={goToLastPage}
//             disabled={currentPage === totalPages}
//             className="h-8 w-8 p-0"
//           >
//             <ChevronsRight className="h-4 w-4" />
//           </Button>
//         </div>
//       </div>
//     </div>
//   )
// }