'use client'

import { createContext, useContext, useEffect, useState, ReactNode } from 'react'

interface User {
  id: string
  email?: string
  mobile?: string
  firstName?: string
  lastName?: string
  role: 'user' | 'admin' | 'clinical_supervisor' | 'support' | 'auditor'
  isVerified: boolean
  is2faEnabled: boolean
  consentVersion?: string
  locale: string
  accessibilityPrefs?: Record<string, any>
}

interface AuthContextType {
  user: User | null
  isLoading: boolean
  isAuthenticated: boolean
  login: (credentials: LoginCredentials) => Promise<void>
  logout: () => void
  refreshToken: () => Promise<void>
  updateProfile: (updates: Partial<User>) => Promise<void>
}

interface LoginCredentials {
  identifier: string // email or mobile
  password?: string
  otp?: string
  totpCode?: string
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  const isAuthenticated = !!user

  // Check for existing session on mount
  useEffect(() => {
    checkAuthStatus()
  }, [])

  const checkAuthStatus = async () => {
    try {
      const token = localStorage.getItem('access_token')
      if (!token) {
        setIsLoading(false)
        return
      }

      // Handle dummy token
      if (token === 'dummy-access-token') {
        const dummyUser = {
          id: 'demo-user-123',
          email: 'demo@alh.com',
          firstName: 'Demo',
          lastName: 'User',
          role: 'user' as const,
          isVerified: true,
          is2faEnabled: false,
          locale: 'en'
        }
        setUser(dummyUser)
        setIsLoading(false)
        return
      }

      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/auth/me`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })

      if (response.ok) {
        const userData = await response.json()
        setUser(userData)
      } else {
        // Token invalid, clear it
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
      }
    } catch (error) {
      console.error('Auth check failed:', error)
      // If backend is unavailable and we have a token, assume dummy user
      const token = localStorage.getItem('access_token')
      if (token && error instanceof TypeError) {
        console.warn('Backend unavailable, using dummy user')
        const dummyUser = {
          id: 'demo-user-123',
          email: 'demo@alh.com',
          firstName: 'Demo',
          lastName: 'User',
          role: 'user' as const,
          isVerified: true,
          is2faEnabled: false,
          locale: 'en'
        }
        setUser(dummyUser)
      }
    } finally {
      setIsLoading(false)
    }
  }

  const login = async (credentials: LoginCredentials) => {
    try {
      // Check for dummy credentials first
      if (credentials.identifier === 'demo@alh.com' && credentials.password === 'demo123') {
        const dummyUser = {
          id: 'demo-user-123',
          email: 'demo@alh.com',
          firstName: 'Demo',
          lastName: 'User',
          role: 'user' as const,
          isVerified: true,
          is2faEnabled: false,
          locale: 'en'
        }
        
        // Store dummy tokens
        localStorage.setItem('access_token', 'dummy-access-token')
        localStorage.setItem('refresh_token', 'dummy-refresh-token')
        
        setUser(dummyUser)
        return
      }

      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(credentials)
      })

      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || 'Login failed')
      }

      const { access_token, refresh_token, user: userData } = await response.json()
      
      // Store tokens
      localStorage.setItem('access_token', access_token)
      localStorage.setItem('refresh_token', refresh_token)
      
      setUser(userData)

      // Log successful authentication for audit
      await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/audit/auth-event`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${access_token}`
        },
        body: JSON.stringify({
          event_type: 'login_success',
          user_id: userData.id,
          timestamp: new Date().toISOString()
        })
      }).catch(console.error)

    } catch (error) {
      // If it's a network error and not dummy credentials, try dummy login
      if (error instanceof TypeError && error.message.includes('fetch')) {
        console.warn('Backend unavailable, using dummy authentication')
        const dummyUser = {
          id: 'demo-user-123',
          email: credentials.identifier,
          firstName: 'Demo',
          lastName: 'User',
          role: 'user' as const,
          isVerified: true,
          is2faEnabled: false,
          locale: 'en'
        }
        
        localStorage.setItem('access_token', 'dummy-access-token')
        localStorage.setItem('refresh_token', 'dummy-refresh-token')
        
        setUser(dummyUser)
        return
      }

      // Log failed authentication attempt
      await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/audit/auth-event`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          event_type: 'login_failed',
          identifier: credentials.identifier,
          timestamp: new Date().toISOString()
        })
      }).catch(console.error)

      throw error
    }
  }

  const logout = async () => {
    try {
      const token = localStorage.getItem('access_token')
      
      if (token) {
        // Notify backend of logout
        await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/auth/logout`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`
          }
        }).catch(console.error)

        // Log logout for audit
        await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/audit/auth-event`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${token}`
          },
          body: JSON.stringify({
            event_type: 'logout',
            user_id: user?.id,
            timestamp: new Date().toISOString()
          })
        }).catch(console.error)
      }

      // Clear local state
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      setUser(null)
    } catch (error) {
      console.error('Logout error:', error)
      // Clear local state even if backend call fails
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      setUser(null)
    }
  }

  const refreshToken = async () => {
    try {
      const refreshToken = localStorage.getItem('refresh_token')
      if (!refreshToken) {
        throw new Error('No refresh token available')
      }

      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/auth/refresh`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ refresh_token: refreshToken })
      })

      if (!response.ok) {
        throw new Error('Token refresh failed')
      }

      const { access_token, refresh_token: newRefreshToken } = await response.json()
      
      localStorage.setItem('access_token', access_token)
      localStorage.setItem('refresh_token', newRefreshToken)

    } catch (error) {
      console.error('Token refresh failed:', error)
      logout()
      throw error
    }
  }

  const updateProfile = async (updates: Partial<User>) => {
    try {
      const token = localStorage.getItem('access_token')
      if (!token) throw new Error('Not authenticated')

      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/auth/profile`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(updates)
      })

      if (!response.ok) {
        throw new Error('Profile update failed')
      }

      const updatedUser = await response.json()
      setUser(updatedUser)

    } catch (error) {
      console.error('Profile update failed:', error)
      throw error
    }
  }

  // Auto-refresh token before expiry
  useEffect(() => {
    if (!isAuthenticated) return

    const interval = setInterval(() => {
      refreshToken().catch(console.error)
    }, 4 * 60 * 1000) // Refresh every 4 minutes (tokens expire in 5)

    return () => clearInterval(interval)
  }, [isAuthenticated])

  return (
    <AuthContext.Provider value={{
      user,
      isLoading,
      isAuthenticated,
      login,
      logout,
      refreshToken,
      updateProfile
    }}>
      {children}
    </AuthContext.Provider>
  )
}