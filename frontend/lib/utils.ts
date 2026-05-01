import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatCurrency(amountPaise: number): string {
  return `₹${(amountPaise / 100).toFixed(2)}`
}

export function formatVital(value: number | undefined, unit: string): string {
  if (value === undefined) return '--'
  return `${value}${unit}`
}

export function getVitalStatus(
  value: number | undefined,
  normalRange: { min: number; max: number },
  criticalRange: { min: number; max: number }
): 'normal' | 'warning' | 'critical' | 'offline' {
  if (value === undefined) return 'offline'
  
  if (value < criticalRange.min || value > criticalRange.max) {
    return 'critical'
  }
  
  if (value < normalRange.min || value > normalRange.max) {
    return 'warning'
  }
  
  return 'normal'
}

export function debounce<T extends (...args: any[]) => any>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: NodeJS.Timeout
  return (...args: Parameters<T>) => {
    clearTimeout(timeout)
    timeout = setTimeout(() => func(...args), wait)
  }
}

export function throttle<T extends (...args: any[]) => any>(
  func: T,
  limit: number
): (...args: Parameters<T>) => void {
  let inThrottle: boolean
  return (...args: Parameters<T>) => {
    if (!inThrottle) {
      func(...args)
      inThrottle = true
      setTimeout(() => (inThrottle = false), limit)
    }
  }
}