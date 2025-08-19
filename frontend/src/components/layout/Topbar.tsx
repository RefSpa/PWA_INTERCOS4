import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { 
  Building2, 
  Calendar, 
  User, 
  Settings, 
  LogOut, 
  Bell,
  Menu,
  X,
  Sun,
  Moon
} from 'lucide-react'
import { useAuth } from '@/store/auth'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'

const navigation = [
  { name: 'Tableau de bord', href: '/dashboard', icon: Building2 },
  { name: 'Import & Saisie', href: '/import', icon: Calendar },
  { name: 'Réconciliation', href: '/reconciliation', icon: User },
  { name: 'Piste d\'audit', href: '/audit', icon: Settings }
]

export default function Topbar() {
  const location = useLocation()
  const { role, entity, period, logout } = useAuth()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [darkMode, setDarkMode] = useState(false)

  const toggleDarkMode = () => {
    setDarkMode(!darkMode)
    document.documentElement.classList.toggle('dark')
  }

  const getRoleLabel = (role: string | null) => {
    const labels = {
      filiale: 'Filiale',
      siege: 'Siège',
      direction: 'Direction'
    }
    return role ? labels[role as keyof typeof labels] : 'Invité'
  }

  const getRoleBadgeVariant = (role: string | null) => {
    const variants = {
      filiale: 'default',
      siege: 'secondary', 
      direction: 'destructive'
    }
    return variants[role as keyof typeof variants] || 'outline'
  }

  return (
    <header className="w-full bg-white/95 backdrop-blur-md border-b border-gray-200 sticky top-0 z-50">
      <div className="w-full sm:px-6 lg:px-8 p-0 mx-[30px] my-0">
        
        <div className="flex h-16 justify-between items-center">
          {/* Logo & Brand */}
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-3">
              {/* <div className="w-16 h-16 bg-gradient-to-br from-blue-600 to-purple-600 rounded-lg flex items-center justify-center"> */}
                {/* <Building2 className="h-5 w-5 text-white" /> */}
                <img src="/logo2.png" alt="icon" className="h-12 w-13 pt-2" />
              {/* </div> */}
              <div>
                <h1 className="text-xl font-bold text-gray-900">INTERCOS</h1>
                <p className="text-xs text-gray-500">Réconciliation Intragroupe</p>
              </div>
            </div>
          </div>

          {/* Desktop Navigation */}
          <nav className="hidden md:flex space-x-1">
            {navigation.map((item) => {
              const isActive = location.pathname === item.href
              const Icon = item.icon
              
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${
                    isActive
                      ? 'bg-primary text-primary-foreground shadow-sm'
                      : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {item.name}
                </Link>
              )
            })}
          </nav>

          {/* Right Side */}
          <div className="flex items-center gap-3">
            {/* Period & Context Info */}
            <div className="hidden lg:flex items-center gap-3 px-3 py-1.5 bg-gray-50 rounded-lg border">
              <Calendar className="h-4 w-4 text-gray-500" />
              <span className="text-sm font-medium text-gray-700">{period}</span>
              {entity && (
                <>
                  <div className="w-1 h-1 bg-gray-300 rounded-full" />
                  <span className="text-sm text-gray-600">{entity}</span>
                </>
              )}
            </div>

            {/* Role Badge */}
            <Badge variant={getRoleBadgeVariant(role) as any} className="hidden sm:inline-flex">
              <User className="h-3 w-3 mr-1" />
              {getRoleLabel(role)}
            </Badge>

            {/* Notifications */}
            <Button variant="ghost" size="icon" className="relative">
              <Bell className="h-4 w-4" />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full"></span>
            </Button>

            {/* Dark Mode Toggle */}
            <Button variant="ghost" size="icon" onClick={toggleDarkMode}>
              {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>

            {/* Profile & Logout */}
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="icon">
                <Settings className="h-4 w-4" />
              </Button>
              <Button variant="ghost" size="icon" onClick={logout}>
                <LogOut className="h-4 w-4" />
              </Button>
            </div>

            {/* Mobile menu button */}
            <Button
              variant="ghost"
              size="icon"
              className="md:hidden"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            >
              {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </Button>
          </div>
        </div>

        {/* Mobile Navigation */}
        {mobileMenuOpen && (
          <div className="md:hidden py-4 border-t border-gray-200 animate-fade-in">
            <div className="space-y-2">
              {navigation.map((item) => {
                const isActive = location.pathname === item.href
                const Icon = item.icon
                
                return (
                  <Link
                    key={item.name}
                    to={item.href}
                    onClick={() => setMobileMenuOpen(false)}
                    className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                      isActive
                        ? 'bg-primary text-primary-foreground'
                        : 'text-gray-700 hover:bg-gray-100'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                    {item.name}
                  </Link>
                )
              })}
              
              {/* Mobile Context Info */}
              <div className="mt-4 pt-4 border-t border-gray-200">
                <div className="flex items-center justify-between px-3 py-2">
                  <div className="flex items-center gap-2">
                    <Calendar className="h-4 w-4 text-gray-500" />
                    <span className="text-sm font-medium text-gray-700">{period}</span>
                  </div>
                  <Badge variant={getRoleBadgeVariant(role) as any} className="text-xs">
                    {getRoleLabel(role)}
                  </Badge>
                </div>
                {entity && (
                  <div className="px-3 py-1">
                    <span className="text-sm text-gray-600">Entité: {entity}</span>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </header>
  )
}