import { Link } from 'react-router-dom'
import Logo from '../components/Logo'

export default function NotFound() {
  return (
    <div className="min-h-[100dvh] bg-gray-950 grid place-items-center p-6 text-center">
      <div>
        <Logo size="lg" />
        <p className="mt-8 font-mono text-blue-400">404</p>
        <h1 className="mt-2 text-2xl font-bold text-white">This page doesn't exist.</h1>
        <p className="mt-2 text-gray-400">The link may be old, or the address has a typo.</p>
        <Link to="/" className="btn-primary inline-block mt-6">Back to AlphaTest</Link>
      </div>
    </div>
  )
}
