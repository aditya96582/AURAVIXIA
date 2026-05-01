'use client'

import { useState } from 'react'
import { Lightbulb, Clock, Zap, Shield, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'

interface TherapyPlan {
  id: string
  name: string
  description: string
  duration: number // minutes
  intensity: number // 0.1 to 1.0
  wavelength: string
  estimatedCost: number // paise
  contraindications: string[]
  benefits: string[]
}

export function TherapyRecommendation() {
  const [selectedPlan, setSelectedPlan] = useState<TherapyPlan | null>(null)

  // Mock recommended plan - would come from skin analysis or clinician
  const recommendedPlan: TherapyPlan = {
    id: 'light-therapy-basic',
    name: 'Light Therapy - Basic',
    description: 'Gentle light therapy session for skin rejuvenation and mood enhancement',
    duration: 20,
    intensity: 0.6,
    wavelength: '630-850nm',
    estimatedCost: 2500, // ₹25
    contraindications: [
      'Pregnancy',
      'Photosensitive medications',
      'Active skin infection',
      'Recent facial surgery'
    ],
    benefits: [
      'Improved skin texture',
      'Enhanced mood',
      'Better sleep quality',
      'Reduced inflammation'
    ]
  }

  const handleStartTherapy = () => {
    // This would navigate to pre-session checklist
    console.log('Starting therapy:', recommendedPlan.id)
  }

  return (
    <div className="bg-white rounded-lg p-6 border border-gray-200">
      <h2 className="text-xl font-semibold mb-4 flex items-center">
        <Lightbulb className="h-5 w-5 mr-2 text-yellow-500" />
        Recommended Therapy
      </h2>

      <div className="border border-blue-200 rounded-lg p-4 bg-blue-50">
        <div className="flex items-start justify-between mb-3">
          <div>
            <h3 className="font-semibold text-blue-900 mb-1">
              {recommendedPlan.name}
            </h3>
            <p className="text-sm text-blue-700 mb-2">
              {recommendedPlan.description}
            </p>
          </div>
          <div className="text-right">
            <div className="text-lg font-bold text-blue-900">
              ₹{(recommendedPlan.estimatedCost / 100).toFixed(2)}
            </div>
            <div className="text-xs text-blue-600">per session</div>
          </div>
        </div>

        {/* Session Details */}
        <div className="grid grid-cols-3 gap-4 mb-4 text-sm">
          <div className="flex items-center">
            <Clock className="h-4 w-4 text-blue-500 mr-1" />
            <span>{recommendedPlan.duration} min</span>
          </div>
          <div className="flex items-center">
            <Zap className="h-4 w-4 text-blue-500 mr-1" />
            <span>{Math.round(recommendedPlan.intensity * 100)}% intensity</span>
          </div>
          <div className="flex items-center">
            <Lightbulb className="h-4 w-4 text-blue-500 mr-1" />
            <span>{recommendedPlan.wavelength}</span>
          </div>
        </div>

        {/* Benefits */}
        <div className="mb-4">
          <h4 className="text-sm font-medium text-blue-900 mb-2">Expected Benefits:</h4>
          <div className="grid grid-cols-2 gap-1 text-xs text-blue-700">
            {recommendedPlan.benefits.map((benefit, index) => (
              <div key={index} className="flex items-center">
                <div className="w-1 h-1 bg-blue-500 rounded-full mr-2"></div>
                {benefit}
              </div>
            ))}
          </div>
        </div>

        {/* Safety Notice */}
        <div className="bg-white border border-blue-200 rounded p-3 mb-4">
          <div className="flex items-start">
            <Shield className="h-4 w-4 text-blue-500 mr-2 mt-0.5" />
            <div>
              <h4 className="text-sm font-medium text-blue-900 mb-1">
                Safety Screening Required
              </h4>
              <p className="text-xs text-blue-700">
                Please confirm you do not have any contraindications before starting therapy.
              </p>
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex space-x-3">
          <Button 
            variant="medical" 
            className="flex-1"
            onClick={handleStartTherapy}
          >
            Start Session
            <ChevronRight className="h-4 w-4 ml-1" />
          </Button>
          <Button variant="outline" size="sm">
            View Details
          </Button>
        </div>
      </div>

      {/* Alternative Options */}
      <div className="mt-4 p-4 bg-gray-50 rounded-lg">
        <h4 className="text-sm font-medium text-gray-900 mb-2">
          Other Options
        </h4>
        <div className="space-y-2 text-sm">
          <button className="flex items-center justify-between w-full text-left p-2 hover:bg-white rounded border border-transparent hover:border-gray-200">
            <span>Free Skin Analysis</span>
            <ChevronRight className="h-4 w-4 text-gray-400" />
          </button>
          <button className="flex items-center justify-between w-full text-left p-2 hover:bg-white rounded border border-transparent hover:border-gray-200">
            <span>Custom Therapy Plan</span>
            <ChevronRight className="h-4 w-4 text-gray-400" />
          </button>
        </div>
      </div>
    </div>
  )
}