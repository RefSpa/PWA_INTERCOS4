import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatCurrency(amount: number, currency = 'MAD'): string {
  return new Intl.NumberFormat('fr-FR', {
    style: 'currency',
    currency: currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 0
  }).format(amount)
}

export function formatDate(date: string): string {
  return new Intl.DateTimeFormat('fr-FR').format(new Date(date))
}

export function getStatusColor(status: string): string {
  const colors = {
    brouillon: 'bg-gray-100 text-gray-800 border-gray-200',
    soumise: 'bg-blue-100 text-blue-800 border-blue-200',
    reconciliation: 'bg-orange-100 text-orange-800 border-orange-200',
    prete: 'bg-green-100 text-green-800 border-green-200',
    definitif: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    gel: 'bg-purple-100 text-purple-800 border-purple-200'
  }
  return colors[status as keyof typeof colors] || 'bg-gray-100 text-gray-800'
}

export function getStatusLabel(status: string): string {
  const labels = {
    brouillon: 'Brouillon',
    soumise: 'Soumise',
    reconciliation: 'Réconciliation',
    prete: 'Prête pour dépôt',
    definitiv: 'Dépôt définitif',
    gel: 'Période gelée'
  }
  return labels[status as keyof typeof labels] || status
}