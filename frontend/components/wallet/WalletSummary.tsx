'use client'

import { useState } from 'react'
import { Wallet, Plus, History, CreditCard } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { formatCurrency } from '@/lib/utils'

interface WalletSummaryProps {
  balance?: number // in paise
  nonRefundableBalance?: number // in paise
}

export function WalletSummary({ 
  balance = 0, 
  nonRefundableBalance = 0 
}: WalletSummaryProps) {
  const [showRecharge, setShowRecharge] = useState(false)
  
  const totalBalance = balance + nonRefundableBalance
  const refundableBalance = balance

  return (
    <div className="bg-white rounded-lg p-6 border border-gray-200">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold flex items-center">
          <Wallet className="h-5 w-5 mr-2 text-blue-500" />
          Auravixia Wallet
        </h3>
        <Button
          variant="outline"
          size="sm"
          onClick={() => setShowRecharge(true)}
        >
          <Plus className="h-4 w-4 mr-1" />
          Add Funds
        </Button>
      </div>

      {/* Balance Display */}
      <div className="space-y-3 mb-4">
        <div className="bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded-lg p-4">
          <div className="text-sm opacity-90 mb-1">Total Balance</div>
          <div className="text-2xl font-bold">
            {formatCurrency(totalBalance)}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 text-sm">
          <div className="bg-green-50 border border-green-200 rounded p-3">
            <div className="text-green-700 font-medium">Refundable</div>
            <div className="text-green-900 font-semibold">
              {formatCurrency(refundableBalance)}
            </div>
          </div>
          <div className="bg-gray-50 border border-gray-200 rounded p-3">
            <div className="text-gray-700 font-medium">Non-refundable</div>
            <div className="text-gray-900 font-semibold">
              {formatCurrency(nonRefundableBalance)}
            </div>
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="space-y-2">
        <Button 
          variant="medical" 
          className="w-full justify-start"
          onClick={() => setShowRecharge(true)}
        >
          <CreditCard className="h-4 w-4 mr-2" />
          Recharge Wallet
        </Button>
        <Button variant="outline" className="w-full justify-start">
          <History className="h-4 w-4 mr-2" />
          Transaction History
        </Button>
      </div>

      {/* Minimum Balance Notice */}
      {totalBalance < 4900 && (
        <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
          <div className="text-sm text-yellow-800">
            <strong>Minimum Balance Required:</strong> ₹49.00
            <br />
            <span className="text-xs">
              This includes a non-refundable service fee for therapy sessions.
            </span>
          </div>
        </div>
      )}

      {/* Recharge Modal would go here */}
      {showRecharge && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
            <h3 className="text-lg font-semibold mb-4">Recharge Wallet</h3>
            <p className="text-gray-600 mb-4">
              Add funds to your Auravixia wallet using UPI or other payment methods.
            </p>
            <div className="flex space-x-3">
              <Button 
                variant="outline" 
                onClick={() => setShowRecharge(false)}
                className="flex-1"
              >
                Cancel
              </Button>
              <Button variant="medical" className="flex-1">
                Continue
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}