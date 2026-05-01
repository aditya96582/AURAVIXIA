import { Metadata } from 'next'
import { HomeScreen } from '@/components/screens/HomeScreen'

export const metadata: Metadata = {
  title: 'ALH Medical - Home',
  description: 'Your personalized medical therapy dashboard',
}

export default function HomePage() {
  return <HomeScreen />
}