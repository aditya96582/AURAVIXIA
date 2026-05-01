'use client'

import { useState, useEffect } from 'react'
import { Heart, Zap, Shield, Clock, Wallet, Settings } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { VitalCard } from '@/components/vitals/VitalCard'
import { WalletSummary } from '@/components/wallet/WalletSummary'
import { TherapyRecommendation } from '@/components/therapy/TherapyRecommendation'
import { LoginForm } from '@/components/auth/LoginForm'
import { useVital } from '@/contexts/VitalContext'
import { useAuth } from '@/contexts/AuthContext'

export function HomeScreen() {
  const { user, logout } = useAuth()
  const { vitals, isConnected } = useVital()
  const [greeting, setGreeting] = useState('')

  useEffect(() => {
    const hour = new Date().getHours()
    if (hour < 12) setGreeting('Good morning')
    else if (hour < 17) setGreeting('Good afternoon')
    else setGreeting('Good evening')
  }, [])

  if (!user) {
    return (
      <div className="medical-container">
        <div className="text-center py-12">
          <h1 className="text-2xl font-bold text-gray-900 mb-4">
            Welcome to ALH Medical
          </h1>
          <p className="text-gray-600 mb-8">
            Please sign in to access your personalized therapy dashboard
          </p>
          <LoginForm />
        </div>
      </div>
    )
  }

  return (
    <div className="medical-container">
      {/* Header */}
      <div className="mb-8 flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            {greeting}, {user.firstName || 'Patient'}
          </h1>
          <p className="text-gray-600">
            Your health and wellness dashboard
          </p>
        </div>
        <Button 
          variant="outline" 
          onClick={logout}
          className="ml-4"
        >
          Logout
        </Button>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <div className="bg-white rounded-lg p-4 border border-gray-200">
          <div className="flex items-center">
            <Heart className="h-8 w-8 text-red-500 mr-3" />
            <div>
              <p className="text-sm text-gray-600">Device Status</p>
              <p className="font-semibold">
                {isConnected ? 'Connected' : 'Offline'}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg p-4 border border-gray-200">
          <div className="flex items-center">
            <Zap className="h-8 w-8 text-blue-500 mr-3" />
            <div>
              <p className="text-sm text-gray-600">Sessions Today</p>
              <p className="font-semibold">0</p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg p-4 border border-gray-200">
          <div className="flex items-center">
            <Shield className="h-8 w-8 text-green-500 mr-3" />
            <div>
              <p className="text-sm text-gray-600">Safety Status</p>
              <p className="font-semibold text-green-600">All Clear</p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg p-4 border border-gray-200">
          <div className="flex items-center">
            <Clock className="h-8 w-8 text-purple-500 mr-3" />
            <div>
              <p className="text-sm text-gray-600">Next Session</p>
              <p className="font-semibold">Not scheduled</p>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column - Vitals & Therapy */}
        <div className="lg:col-span-2 space-y-6">
          {/* Current Vitals */}
          <div className="bg-white rounded-lg p-6 border border-gray-200">
            <h2 className="text-xl font-semibold mb-4 flex items-center">
              <Heart className="h-5 w-5 mr-2 text-red-500" />
              Current Vitals
            </h2>
            
            {isConnected && vitals ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <VitalCard
                  label="Heart Rate"
                  value={vitals.heartRate}
                  unit="bpm"
                  normalRange={{ min: 60, max: 100 }}
                  criticalRange={{ min: 40, max: 180 }}
                />
                <VitalCard
                  label="SpO₂"
                  value={vitals.spO2}
                  unit="%"
                  normalRange={{ min: 95, max: 100 }}
                  criticalRange={{ min: 88, max: 100 }}
                />
                {vitals.bloodPressure && (
                  <>
                    <VitalCard
                      label="Systolic BP"
                      value={vitals.bloodPressure.systolic}
                      unit="mmHg"
                      normalRange={{ min: 90, max: 140 }}
                      criticalRange={{ min: 85, max: 180 }}
                    />
                    <VitalCard
                      label="Diastolic BP"
                      value={vitals.bloodPressure.diastolic}
                      unit="mmHg"
                      normalRange={{ min: 60, max: 90 }}
                      criticalRange={{ min: 50, max: 110 }}
                    />
                  </>
                )}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                <Heart className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                <p>Connect your Vital Band to see real-time monitoring</p>
                <Button variant="outline" className="mt-4">
                  Connect Device
                </Button>
              </div>
            )}
          </div>

          {/* Recommended Therapy */}
          <TherapyRecommendation />
        </div>

        {/* Right Column - Wallet & Quick Actions */}
        <div className="space-y-6">
          {/* Wallet */}
          <WalletSummary />

          {/* Quick Actions */}
          <div className="bg-white rounded-lg p-6 border border-gray-200">
            <h3 className="text-lg font-semibold mb-4">Quick Actions</h3>
            <div className="space-y-3">
              <Button variant="medical" className="w-full justify-start">
                <Zap className="h-4 w-4 mr-2" />
                Start Light Therapy
              </Button>
              <Button variant="outline" className="w-full justify-start">
                <Wallet className="h-4 w-4 mr-2" />
                Add Funds
              </Button>
              <Button variant="outline" className="w-full justify-start">
                <Settings className="h-4 w-4 mr-2" />
                Settings
              </Button>
            </div>
          </div>

          {/* Safety Notice */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <div className="flex items-start">
              <Shield className="h-5 w-5 text-blue-500 mr-2 mt-0.5" />
              <div>
                <h4 className="font-medium text-blue-900 mb-1">
                  Safety First
                </h4>
                <p className="text-sm text-blue-700">
                  Your vital signs are continuously monitored during therapy. 
                  Sessions will automatically stop if any safety thresholds are exceeded.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}