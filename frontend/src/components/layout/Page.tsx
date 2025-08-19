import { ReactNode } from 'react'
import Topbar from './Topbar'

interface PageProps {
  title: string
  children: ReactNode
  headerAction?: ReactNode
  subtitle?: string
}

export default function Page({ title, children, headerAction, subtitle }: PageProps) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      <Topbar />
      
      <main className="w-full sm:px-6 lg:px-8 p-4 mx-[30px] my-0">
        {/* Page Header */}
        <div className="mb-4 mt-4">
          <div className="flex items-center justify-between">
            <div className="flex items-baseline gap-3">
              <h1 className="text-3xl font-bold text-gray-900">{title}</h1>
              {subtitle && (
                <p className="text-lg text-gray-600">{subtitle}</p>
              )}
            </div>
            {headerAction && (
              <div className="flex items-center gap-3">
                {headerAction}
              </div>
            )}
          </div>
        </div>

        {/* Page Content */}
        <div className="animate-fade-in">
          {children}
        </div>
      </main>
    </div>
  )
}