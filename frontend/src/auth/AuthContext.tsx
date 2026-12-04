import { createContext, useContext, useState } from 'react'
import type { ReactNode } from 'react'

export type UserProfile = {
  id: number
  username: string
  role: 'admin' | 'viewer'
  is_active: boolean
}

type AuthContextValue = {
  token: string | null
  profile: UserProfile | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  apiFetch: (path: string, options?: RequestInit) => Promise<Response>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null)
  const [profile, setProfile] = useState<UserProfile | null>(null)

  async function login(username: string, password: string) {
    const response = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    })

    if (!response.ok) {
      throw new Error('Invalid username or password')
    }

    const auth = await response.json() as { access_token: string }

    const profileResponse = await fetch('/api/auth/me', {
      headers: { Authorization: `Bearer ${auth.access_token}` },
    })
    if (!profileResponse.ok) {
      throw new Error('Unable to load user profile')
    }

    const user = await profileResponse.json() as UserProfile
    setToken(auth.access_token)
    setProfile(user)
  }

  function logout() {
    setToken(null)
    setProfile(null)
  }

  async function apiFetch(path: string, options: RequestInit = {}) {
    const headers = new Headers(options.headers)
    if (token) headers.set('Authorization', `Bearer ${token}`)

    const response = await fetch(`/api${path}`, { ...options, headers })
    if (response.status === 401) {
      logout()
    }
    return response
  }

  return (
    <AuthContext.Provider value={{ token, profile, login, logout, apiFetch }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
