'use client'

import { createContext, useContext, useEffect, useState } from 'react'
import { AuthProvider } from '@/contexts/AuthContext'
import { VitalProvider } from '@/contexts/VitalContext'
import { ThemeProvider } from '@/contexts/ThemeContext'
import { ToastProvider, ToastViewport } from '@/components/ui/toast'

interface AppContextType {
  isOnline: boolean
  emergencyMode: boolean
  setEmergencyMode: (mode: boolean) => void
}

const AppContext = createContext<AppContextType | undefined>(undefined)

export function useApp() {
  const context = useContext(AppContext)
  if (!context) {
    throw new Error('useApp must be used within AppProvider')
  }
  return context
}

export function Providers({ children }: { children: React.ReactNode }) {
  const [isOnline, setIsOnline] = useState(true)
  const [emergencyMode, setEmergencyMode] = useState(false)

  useEffect(() => {
    const handleOnline = () => setIsOnline(true)
    const handleOffline = () => setIsOnline(false)

    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])

  return (
    <AppContext.Provider value={{ isOnline, emergencyMode, setEmergencyMode }}>
      <ThemeProvider>
        <AuthProvider>
          <VitalProvider>
            <ToastProvider>
              {children}
              <ToastViewport />
            </ToastProvider>
          </VitalProvider>
        </AuthProvider>
      </ThemeProvider>
    </AppContext.Provider>
  )
}