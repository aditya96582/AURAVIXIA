'use client'

import { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { useApp } from '@/app/providers'

export interface VitalData {
  heartRate: number
  spO2: number
  respiratoryRate?: number
  bloodPressure?: {
    systolic: number
    diastolic: number
  }
  temperature?: number
  gsr?: number
  hrv?: number
  timestamp: Date
  quality: 'good' | 'fair' | 'poor'
  artifacts: boolean
}

interface VitalContextType {
  vitals: VitalData | null
  isConnected: boolean
  sessionId: string | null
  autoStopReason: string | null
  emergencyStop: (reason: string) => void
  startSession: (planId: string) => Promise<string>
  endSession: () => void
  connect: () => void
  disconnect: () => void
}

const VitalContext = createContext<VitalContextType | undefined>(undefined)

export function useVital() {
  const context = useContext(VitalContext)
  if (!context) {
    throw new Error('useVital must be used within VitalProvider')
  }
  return context
}

export function VitalProvider({ children }: { children: React.ReactNode }) {
  const [vitals, setVitals] = useState<VitalData | null>(null)
  const [isConnected, setIsConnected] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [autoStopReason, setAutoStopReason] = useState<string | null>(null)
  const [ws, setWs] = useState<WebSocket | null>(null)
  const [mockInterval, setMockInterval] = useState<NodeJS.Timeout | null>(null)
  const { setEmergencyMode } = useApp()

  // Auto-stop thresholds
  const checkAutoStop = useCallback((vital: VitalData) => {
    const { heartRate, spO2, bloodPressure } = vital
    
    // Critical thresholds that trigger immediate stop
    if (heartRate < 40) {
      return 'Heart rate critically low (< 40 bpm)'
    }
    if (heartRate > 180) {
      return 'Heart rate critically high (> 180 bpm)'
    }
    if (spO2 < 88) {
      return 'Oxygen saturation critically low (< 88%)'
    }
    if (bloodPressure) {
      if (bloodPressure.systolic > 180) {
        return 'Systolic blood pressure critically high (> 180 mmHg)'
      }
      if (bloodPressure.diastolic > 110) {
        return 'Diastolic blood pressure critically high (> 110 mmHg)'
      }
      if (bloodPressure.systolic < 85) {
        return 'Systolic blood pressure critically low (< 85 mmHg)'
      }
      if (bloodPressure.diastolic < 50) {
        return 'Diastolic blood pressure critically low (< 50 mmHg)'
      }
    }
    
    return null
  }, [])

  const emergencyStop = useCallback((reason: string) => {
    console.log('EMERGENCY STOP:', reason)
    setAutoStopReason(reason)
    setEmergencyMode(true)
    
    // Send emergency stop to backend
    if (ws && sessionId) {
      ws.send(JSON.stringify({
        type: 'emergency_stop',
        sessionId,
        reason,
        timestamp: new Date().toISOString()
      }))
    }
    
    // Log critical incident
    fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/audit/critical-incident`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        type: 'emergency_stop',
        reason,
        sessionId,
        vitals: vitals ? {
          heartRate: vitals.heartRate,
          spO2: vitals.spO2,
          bloodPressure: vitals.bloodPressure
        } : null,
        timestamp: new Date().toISOString()
      })
    }).catch(console.error)
  }, [ws, sessionId, vitals, setEmergencyMode])

  const connect = useCallback(() => {
    if (ws) return

    const wsUrl = process.env.NEXT_PUBLIC_WS_URL ? 
      `${process.env.NEXT_PUBLIC_WS_URL}/api/v1/vitals/stream` : 
      `ws://localhost:8000/api/v1/vitals/stream`
    
    try {
      const websocket = new WebSocket(wsUrl)
      
      websocket.onopen = () => {
        console.log('Vital monitoring connected')
        setIsConnected(true)
      }
      
      websocket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          
          if (data.type === 'vital_data') {
            const vitalData: VitalData = {
              ...data.vitals,
              timestamp: new Date(data.vitals.timestamp)
            }
            
            setVitals(vitalData)
            
            // Check for auto-stop conditions
            const stopReason = checkAutoStop(vitalData)
            if (stopReason && sessionId) {
              emergencyStop(stopReason)
            }
          } else if (data.type === 'session_started') {
            setSessionId(data.sessionId)
          } else if (data.type === 'session_ended') {
            setSessionId(null)
            setAutoStopReason(null)
            setEmergencyMode(false)
          }
        } catch (error) {
          console.error('Error parsing vital data:', error)
        }
      }
      
      websocket.onclose = () => {
        console.log('Vital monitoring disconnected')
        setIsConnected(false)
        setWs(null)
        
        // Start mock data if backend unavailable
        startMockVitals()
      }
      
      websocket.onerror = (error) => {
        console.error('WebSocket error:', error)
        // Start mock data if connection fails
        startMockVitals()
      }
      
      setWs(websocket)
    } catch (error) {
      console.error('Failed to connect to WebSocket:', error)
      // Start mock data if WebSocket creation fails
      startMockVitals()
    }
  }, [ws, checkAutoStop, emergencyStop, sessionId, setEmergencyMode])

  const disconnect = useCallback(() => {
    if (ws) {
      ws.close()
      setWs(null)
    }
    if (mockInterval) {
      clearInterval(mockInterval)
      setMockInterval(null)
    }
    setIsConnected(false)
    setVitals(null)
  }, [ws, mockInterval])

  const startSession = useCallback(async (planId: string): Promise<string> => {
    const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/sessions/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ planId })
    })
    
    if (!response.ok) {
      throw new Error('Failed to start session')
    }
    
    const { sessionId: newSessionId } = await response.json()
    setSessionId(newSessionId)
    return newSessionId
  }, [])

  const endSession = useCallback(() => {
    if (sessionId && ws) {
      ws.send(JSON.stringify({
        type: 'end_session',
        sessionId
      }))
    }
    setSessionId(null)
    setAutoStopReason(null)
    setEmergencyMode(false)
  }, [sessionId, ws, setEmergencyMode])

  // Mock vital data generator for testing
  const startMockVitals = useCallback(() => {
    if (mockInterval) return // Prevent multiple intervals
    
    console.log('Starting mock vital data for testing')
    setIsConnected(true)
    
    const generateMockVital = (): VitalData => {
      const baseHR = 75
      const baseSPO2 = 98
      const baseSystolic = 120
      const baseDiastolic = 80
      
      return {
        heartRate: Math.round(baseHR + (Math.random() - 0.5) * 20),
        spO2: Math.round(baseSPO2 + (Math.random() - 0.5) * 4),
        bloodPressure: {
          systolic: Math.round(baseSystolic + (Math.random() - 0.5) * 20),
          diastolic: Math.round(baseDiastolic + (Math.random() - 0.5) * 15)
        },
        temperature: 36.5 + (Math.random() - 0.5) * 1,
        timestamp: new Date(),
        quality: Math.random() > 0.8 ? 'fair' : 'good',
        artifacts: Math.random() > 0.9
      }
    }
    
    // Generate initial vital
    const initialVital = generateMockVital()
    setVitals(initialVital)
    
    // Update vitals every 3 seconds
    const interval = setInterval(() => {
      const newVital = generateMockVital()
      setVitals(newVital)
    }, 3000)
    
    setMockInterval(interval)
  }, [mockInterval])

  useEffect(() => {
    // Only start mock vitals if no WebSocket connection
    if (!ws && !mockInterval) {
      const timer = setTimeout(() => {
        startMockVitals()
      }, 1000)
      
      return () => clearTimeout(timer)
    }
  }, [ws, mockInterval, startMockVitals])
  
  useEffect(() => {
    return () => {
      if (mockInterval) {
        clearInterval(mockInterval)
      }
      if (ws) {
        ws.close()
      }
    }
  }, [])

  return (
    <VitalContext.Provider value={{
      vitals,
      isConnected,
      sessionId,
      autoStopReason,
      emergencyStop,
      startSession,
      endSession,
      connect,
      disconnect
    }}>
      {children}
    </VitalContext.Provider>
  )
}