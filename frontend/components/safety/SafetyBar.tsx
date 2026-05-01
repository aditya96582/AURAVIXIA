'use client'

import { useState, useEffect } from 'react'
import { AlertTriangle, Heart, Wifi, WifiOff } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useVital } from '@/contexts/VitalContext'
import { useApp } from '@/app/providers'
import { EmergencyStopDialog } from './EmergencyStopDialog'

export function SafetyBar() {
  const { vitals, isConnected, emergencyStop } = useVital()
  const { isOnline, emergencyMode } = useApp()
  const [showEmergencyDialog, setShowEmergencyDialog] = useState(false)

  const handleEmergencyStop = () => {
    setShowEmergencyDialog(true)
  }

  const confirmEmergencyStop = () => {
    emergencyStop('Manual emergency stop activated')
    setShowEmergencyDialog(false)
  }

  const getVitalStatus = () => {
    if (!isConnected) return 'offline'
    if (!vitals) return 'offline'
    
    const { heartRate, spO2, bloodPressure } = vitals
    
    // Critical thresholds
    if (heartRate < 40 || heartRate > 180) return 'critical'
    if (spO2 < 88) return 'critical'
    if (bloodPressure?.systolic > 180 || bloodPressure?.diastolic > 110) return 'critical'
    
    // Warning thresholds
    if (heartRate < 50 || heartRate > 150) return 'warning'
    if (spO2 < 92) return 'warning'
    if (bloodPressure?.systolic > 160 || bloodPressure?.diastolic > 100) return 'warning'
    
    return 'normal'
  }

  const vitalStatus = getVitalStatus()

  return (
    <>
      <div className={`safety-bar ${emergencyMode ? 'bg-red-100 border-red-500' : ''}`}>
        <div className="flex items-center justify-between max-w-7xl mx-auto px-4">
          {/* Connection Status */}
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              {isOnline ? (
                <Wifi className="h-4 w-4 text-green-500" />
              ) : (
                <WifiOff className="h-4 w-4 text-red-500" />
              )}
              <span className="text-sm font-medium">
                {isOnline ? 'Online' : 'Offline'}
              </span>
            </div>

            {/* Vital Status */}
            <div className="flex items-center space-x-2">
              <Heart 
                className={`h-4 w-4 ${
                  vitalStatus === 'critical' ? 'text-red-500 animate-heartbeat' :
                  vitalStatus === 'warning' ? 'text-yellow-500' :
                  vitalStatus === 'normal' ? 'text-green-500' :
                  'text-gray-400'
                }`}
              />
              <span className="text-sm font-medium">
                {isConnected ? (
                  vitals ? (
                    <>
                      HR: {vitals.heartRate} | SpO₂: {vitals.spO2}%
                      {vitals.bloodPressure && (
                        <> | BP: {vitals.bloodPressure.systolic}/{vitals.bloodPressure.diastolic}</>
                      )}
                    </>
                  ) : (
                    'Connecting...'
                  )
                ) : (
                  'Device Offline'
                )}
              </span>
            </div>
          </div>

          {/* Emergency Controls */}
          <div className="flex items-center space-x-4">
            {emergencyMode && (
              <div className="flex items-center space-x-2 text-red-600">
                <AlertTriangle className="h-4 w-4" />
                <span className="text-sm font-bold">EMERGENCY MODE</span>
              </div>
            )}
            
            <Button
              onClick={handleEmergencyStop}
              className="emergency-stop-btn h-8 px-4 py-1 text-sm"
              aria-label="Emergency Stop - Immediately halt all therapy"
            >
              EMERGENCY STOP
            </Button>
          </div>
        </div>
      </div>

      <EmergencyStopDialog
        open={showEmergencyDialog}
        onOpenChange={setShowEmergencyDialog}
        onConfirm={confirmEmergencyStop}
      />
    </>
  )
}