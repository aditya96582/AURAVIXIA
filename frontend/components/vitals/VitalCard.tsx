'use client'

import { Heart, TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { formatVital, getVitalStatus } from '@/lib/utils'

interface VitalCardProps {
  label: string
  value: number | undefined
  unit: string
  normalRange: { min: number; max: number }
  criticalRange: { min: number; max: number }
  trend?: 'up' | 'down' | 'stable'
  previousValue?: number
}

export function VitalCard({
  label,
  value,
  unit,
  normalRange,
  criticalRange,
  trend,
  previousValue
}: VitalCardProps) {
  const status = getVitalStatus(value, normalRange, criticalRange)
  
  const getStatusColor = () => {
    switch (status) {
      case 'critical':
        return 'border-red-500 bg-red-50'
      case 'warning':
        return 'border-yellow-500 bg-yellow-50'
      case 'normal':
        return 'border-green-500 bg-green-50'
      default:
        return 'border-gray-300 bg-gray-50'
    }
  }

  const getTextColor = () => {
    switch (status) {
      case 'critical':
        return 'text-red-900'
      case 'warning':
        return 'text-yellow-900'
      case 'normal':
        return 'text-green-900'
      default:
        return 'text-gray-600'
    }
  }

  const getTrendIcon = () => {
    if (!trend) return null
    
    switch (trend) {
      case 'up':
        return <TrendingUp className="h-4 w-4 text-red-500" />
      case 'down':
        return <TrendingDown className="h-4 w-4 text-blue-500" />
      case 'stable':
        return <Minus className="h-4 w-4 text-gray-500" />
    }
  }

  return (
    <div className={`vital-card ${getStatusColor()}`}>
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm font-medium text-gray-700">{label}</h3>
        <div className="flex items-center space-x-1">
          {getTrendIcon()}
          <Heart 
            className={`h-4 w-4 ${
              status === 'critical' ? 'animate-heartbeat text-red-500' :
              status === 'normal' ? 'text-green-500' : 'text-gray-400'
            }`}
          />
        </div>
      </div>
      
      <div className="flex items-baseline justify-between">
        <div>
          <span className={`text-2xl font-bold ${getTextColor()}`}>
            {formatVital(value, '')}
          </span>
          <span className="text-sm text-gray-600 ml-1">{unit}</span>
        </div>
        
        {previousValue && value && (
          <div className="text-xs text-gray-500">
            {value > previousValue ? '+' : ''}{(value - previousValue).toFixed(1)}
          </div>
        )}
      </div>
      
      <div className="mt-2 text-xs text-gray-600">
        Normal: {normalRange.min}-{normalRange.max} {unit}
      </div>
      
      {status === 'critical' && (
        <div className="mt-2 text-xs font-medium text-red-700 bg-red-100 px-2 py-1 rounded">
          ⚠️ Critical - Monitoring closely
        </div>
      )}
      
      {status === 'warning' && (
        <div className="mt-2 text-xs font-medium text-yellow-700 bg-yellow-100 px-2 py-1 rounded">
          ⚡ Outside normal range
        </div>
      )}
    </div>
  )
}