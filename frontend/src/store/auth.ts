import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { authApi } from '@/services/api'
import { toast } from 'sonner'

export type Role = 'filiale' | 'siege' | 'direction'

interface User {
  id: string
  username: string
  email: string
  entity_code: string
  role: string
}

interface AuthState {
  role: Role | null
  entity: string | null
  period: string
  user: User | null
  token: string | null
  isLoading: boolean
  loginAs: (role: Role, entity?: string) => Promise<void>
  setPeriod: (p: string) => void
  logout: () => Promise<void>
}

export const useAuth = create<AuthState>()(
  persist(
    (set, get) => ({
      role: null,
      entity: null,
      period: new Date().toISOString().slice(0, 7), // Current month YYYY-MM
      user: null,
      token: null,
      isLoading: false,

      loginAs: async (role: Role, entity?: string) => {
        set({ isLoading: true })
        
        try {
          // For demo purposes, use default credentials
          // In production, this would be passed from a login form
          const response = await authApi.login('admin', 'password', entity)
          
          set({ 
            role, 
            entity: entity || response.user?.entity_code || null,
            user: response.user,
            token: response.access_token,
            isLoading: false
          })
          toast.info('✅ Authentication successful:'+response.user)
          console.log('✅ Authentication successful:', response.user)
        } catch (error) {
          console.error('❌ Authentication failed:', error)
          // Fallback to local auth for demo
          set({ 
            role, 
            entity: entity || null,
            user: {
              id: 'demo-user',
              username: 'admin',
              email: 'admin@intercos.com', 
              entity_code: entity || 'DISLOG',
              role: role
            },
            isLoading: false
          })
        }
      },

      setPeriod: (period: string) => {
        set({ period })
      },

      logout: async () => {
        const { token } = get()
        
        try {
          if (token) {
            await authApi.logout()
          }
        } catch (error) {
          console.error('Logout error:', error)
        } finally {
          set({ 
            role: null, 
            entity: null,
            user: null,
            token: null
          })
        }
      }
    }),
    {
      name: 'intercos-auth',
      partialize: (state) => ({
        role: state.role,
        entity: state.entity,
        period: state.period,
        user: state.user,
        token: state.token
      })
    }
  )
)