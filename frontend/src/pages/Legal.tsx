import { Link } from 'react-router-dom'
import Logo from '../components/Logo'

export default function Legal() {
  return (
    <div className="min-h-[100dvh] bg-gray-950 text-gray-300">
      <div className="max-w-2xl mx-auto px-5 py-10">
        <Link to="/"><Logo /></Link>
        <h1 className="mt-10 text-2xl font-bold text-white">Privacy & terms</h1>
        <p className="mt-2 text-sm text-gray-500">Last updated November 2026</p>

        <h2 id="privacy" className="mt-8 text-lg font-semibold text-white">Privacy</h2>
        <ul className="mt-3 space-y-2 list-disc pl-5 text-sm leading-relaxed">
          <li>AlphaTest is a portfolio demo. If you create an account, your email and a salted hash of your password are kept <b>in server memory only</b>. They are never written to a database and disappear whenever the server restarts.</li>
          <li>Your sign-in token and email are stored in your own browser (local storage) so you stay signed in. Signing out removes the token.</li>
          <li>There are no ads, no tracking cookies and no third-party analytics. Your data is never sold or shared.</li>
          <li>The page loads its fonts from Google Fonts, which sees your IP address like any website request.</li>
          <li>Backtests request public price data from Yahoo Finance; the ticker and dates you choose are sent to it.</li>
        </ul>

        <h2 id="terms" className="mt-8 text-lg font-semibold text-white">Terms</h2>
        <ul className="mt-3 space-y-2 list-disc pl-5 text-sm leading-relaxed">
          <li>AlphaTest is for research and education. Nothing here is investment advice, and past performance does not predict future results.</li>
          <li>Results depend on third-party data that may be delayed, adjusted or wrong. The service is provided as is, with no warranty.</li>
          <li>Please don't abuse the service (for example, automated high-volume requests). Requests are rate-limited.</li>
        </ul>
        <p className="mt-8 text-sm">Questions? Reach me on <a className="text-blue-400 hover:text-blue-300" href="https://www.linkedin.com/in/tutu-mtetwa" target="_blank" rel="noreferrer">LinkedIn</a>.</p>
      </div>
    </div>
  )
}
