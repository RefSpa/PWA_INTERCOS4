import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export type Role = 'filiale' | 'siege' | 'direction'

interface AuthState {
  role: Role | null
  entity: string | null
  period: string
  loginAs: (role: Role, entity?: string) => void
  setPeriod: (p: string) => void
  logout: () => void
}

export const useAuth = create<AuthState>()(
  persist(
    (set, get) => ({
      role: null,
      entity: null,
      period: new Date().toISOString().slice(0, 7), // Current month YYYY-MM

      loginAs: (role: Role, entity?: string) => {
        set({ 
          role, 
          entity: entity || null 
        })
      },

      setPeriod: (period: string) => {
        set({ period })
      },

      logout: () => {
        set({ 
          role: null, 
          entity: null 
        })
      }
    }),
    {
      name: 'intercos-auth',
      partialize: (state) => ({
        role: state.role,
        entity: state.entity,
        period: state.period
      })
    }
  )
)