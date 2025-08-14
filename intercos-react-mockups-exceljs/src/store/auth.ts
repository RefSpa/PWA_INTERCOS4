
import { create } from 'zustand'

export type Role = 'filiale' | 'siege' | 'direction'
interface AuthState {
  role: Role | null
  entity: string | null
  period: string
  loginAs: (role: Role, entity?: string) => void
  setPeriod: (p: string) => void
  logout: () => void
}

export const useAuth = create<AuthState>((set) => ({
  role: null,
  entity: null,
  period: new Date().toISOString().slice(0,7),
  loginAs: (role, entity) => set({ role, entity: entity ?? null }),
  setPeriod: (p) => set({ period: p }),
  logout: () => set({ role: null, entity: null })
}))
