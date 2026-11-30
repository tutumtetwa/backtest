import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip, CartesianGrid } from 'recharts'
import { ArrowRight, Github, Layers, LineChart as LineIcon, Play, ShieldCheck, Gauge, FlaskConical } from 'lucide-react'
import toast from 'react-hot-toast'
import Logo from '../components/Logo'
import { GITHUB_URL } from '../components/Layout'
import { signInDemo, errorMessage } from '../lib/demo'
import { signedPct } from '../lib/format'
import sample from '../lib/sampleRun.json'

const FEATURES = [
  { icon: Layers, title: '9 strategies, tunable', body: 'Moving-average crossovers, RSI, MACD, Bollinger Bands, breakouts and ICT order blocks, each with validated parameter ranges.' },
  { icon: Gauge, title: 'Real performance metrics', body: 'Total return, CAGR, Sharpe and Sortino ratios, max drawdown and its duration, win rate, profit factor and time in market.' },
  { icon: LineIcon, title: 'Benchmarked against buy & hold', body: 'Every run is compared with simply holding the stock over the same window, so you can see whether the strategy actually added anything.' },
  { icon: Play, title: 'Bar-by-bar market replay', body: 'Step through a session candle by candle and paper-trade it. Recent sessions use real 1-minute bars; older ones are clearly labeled simulations.' },
  { icon: FlaskConical, title: 'Tested engine', body: 'Unit tests check P&L, commissions, drawdown and Sharpe by hand, and prove signals never use future prices (no look-ahead).' },
  { icon: ShieldCheck, title: 'Validated, rate-limited API', body: 'Tickers, dates and parameters are validated server-side, errors never leak internals, and sign-in uses signed, expiring JWTs.' },
]

const STACK = ['React 18', 'TypeScript', 'Tailwind', 'Zustand', 'Recharts', 'FastAPI', 'pandas', 'NumPy', 'pytest', 'Vercel']

function DemoButton({ className = '' }: { className?: string }) {
  const navigate = useNavigate()
  const [busy, setBusy] = useState(false)
  return (
    <button
      onClick={async () => {
        setBusy(true)
        try {
          await signInDemo()
          navigate('/backtest')
        } catch (e) {
          toast.error(errorMessage(e, 'Could not open the demo. Please try again.'))
        } finally {
          setBusy(false)
        }
      }}
      disabled={busy}
      className={`btn-primary inline-flex items-center justify-center gap-2 px-5 py-3 text-base ${className}`}
    >
      {busy ? 'Opening demo…' : 'Launch live demo'} <ArrowRight className="w-4 h-4" aria-hidden />
    </button>
  )
}

export default function Landing() {
  const s = sample.strategy_metrics
  const b = sample.benchmark_metrics
  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      <header className="max-w-6xl mx-auto px-5 h-16 flex items-center justify-between">
        <Logo />
        <nav className="flex items-center gap-2 sm:gap-4 text-sm">
          <a href={GITHUB_URL} target="_blank" rel="noreferrer" className="hidden sm:inline-flex items-center gap-1.5 text-gray-400 hover:text-white">
            <Github className="w-4 h-4" aria-hidden /> GitHub
          </a>
          <Link to="/login" className="text-gray-300 hover:text-white px-3 py-2">Sign in</Link>
        </nav>
      </header>

      <main>
        {/* Hero */}
        <section className="max-w-6xl mx-auto px-5 pt-10 sm:pt-16 pb-14 grid lg:grid-cols-[1.05fr_1fr] gap-10 items-center">
          <div>
            <p className="inline-flex items-center gap-2 text-xs font-medium text-blue-300 bg-blue-500/10 border border-blue-500/20 rounded-full px-3 py-1 mb-5">
              Strategy research on real market data
            </p>
            <h1 className="text-4xl sm:text-5xl font-bold tracking-tight leading-[1.08] text-white">
              Test a trading idea before you risk a dollar on it.
            </h1>
            <p className="mt-5 text-lg text-gray-400 leading-relaxed max-w-xl">
              AlphaTest runs trading strategies against years of daily price history, measures them like a quant would,
              and shows whether they beat simply buying and holding.
            </p>
            <div className="mt-8 flex flex-col sm:flex-row gap-3">
              <DemoButton />
              <a href={GITHUB_URL} target="_blank" rel="noreferrer" className="btn-secondary inline-flex items-center justify-center gap-2 px-5 py-3 text-base">
                <Github className="w-4 h-4" aria-hidden /> View the code
              </a>
            </div>
            <p className="mt-3 text-xs text-gray-500">No sign-up: the demo opens straight into a backtest.</p>
          </div>

          {/* Real result preview */}
          <figure className="card p-5 shadow-2xl shadow-blue-950/40">
            <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2 sm:gap-3 mb-3">
              <div>
                <p className="text-sm font-semibold text-white">{sample.symbol} · {sample.strategy}</p>
                <p className="text-xs text-gray-500">{sample.from} → {sample.to}, $10,000 start</p>
              </div>
              <div className="flex gap-3 text-xs whitespace-nowrap">
                <span className="flex items-center gap-1.5 text-gray-300"><i className="w-3 h-0.5 bg-blue-400 inline-block" /> Strategy</span>
                <span className="flex items-center gap-1.5 text-gray-400"><i className="w-3 h-0.5 bg-gray-500 inline-block" /> Buy & hold</span>
              </div>
            </div>
            <div className="h-48 sm:h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={sample.points} margin={{ top: 4, right: 4, left: 0, bottom: 0 }}>
                  <CartesianGrid stroke="#1f2937" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="t" tick={{ fill: '#6b7280', fontSize: 11 }} tickLine={false} axisLine={false} tickFormatter={(v) => v.slice(0, 7)} minTickGap={40} />
                  <YAxis domain={['auto', 'auto']} tick={{ fill: '#6b7280', fontSize: 11 }} tickLine={false} axisLine={false} width={46} tickFormatter={(v) => `$${(v / 1000).toFixed(1)}k`} />
                  <Tooltip contentStyle={{ background: '#111827', border: '1px solid #374151', borderRadius: 8 }} labelStyle={{ color: '#9ca3af' }}
                    formatter={(v: number, k: string) => [`$${v.toLocaleString()}`, k === 's' ? 'Strategy' : 'Buy & hold']} />
                  <Line type="monotone" dataKey="b" stroke="#6b7280" strokeWidth={1.5} dot={false} />
                  <Line type="monotone" dataKey="s" stroke="#60a5fa" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <dl className="grid grid-cols-3 gap-2 mt-4 text-center">
              {[
                ['Return', signedPct(s.total_return_pct), signedPct(b.total_return_pct)],
                ['Max drawdown', `${s.max_drawdown_pct.toFixed(1)}%`, `${b.max_drawdown_pct.toFixed(1)}%`],
                ['Trades', String(s.total_trades), '1'],
              ].map(([k, sv, bv]) => (
                <div key={k} className="rounded-lg bg-gray-950/60 border border-gray-800 py-2">
                  <dt className="text-[11px] uppercase tracking-wide text-gray-500">{k}</dt>
                  <dd className="font-mono text-sm text-white mt-0.5">{sv}</dd>
                  <dd className="font-mono text-[11px] text-gray-500">vs {bv}</dd>
                </div>
              ))}
            </dl>
            <figcaption className="mt-3 text-[11px] text-gray-500">A real run from this engine. Past performance says little about the future.</figcaption>
          </figure>
        </section>

        {/* Features */}
        <section className="border-t border-gray-900 bg-gray-950">
          <div className="max-w-6xl mx-auto px-5 py-16">
            <h2 className="text-2xl font-bold text-white">What it does</h2>
            <div className="mt-8 grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {FEATURES.map(({ icon: Icon, title, body }) => (
                <div key={title} className="card p-5">
                  <Icon className="w-5 h-5 text-blue-400" aria-hidden />
                  <h3 className="mt-3 font-semibold text-white">{title}</h3>
                  <p className="mt-1.5 text-sm text-gray-400 leading-relaxed">{body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* How it works */}
        <section className="border-t border-gray-900">
          <div className="max-w-6xl mx-auto px-5 py-16">
            <h2 className="text-2xl font-bold text-white">How it works</h2>
            <ol className="mt-8 grid md:grid-cols-4 gap-3 text-sm">
              {[
                ['React + TypeScript dashboard', 'You pick a ticker, dates and a strategy. Zustand holds state; Recharts draws the results.'],
                ['FastAPI service', 'Validates every input, rate-limits by IP and signs sessions with expiring JWTs.'],
                ['pandas / NumPy engine', 'Generates signals, simulates fills and commissions, then computes the metrics and benchmark.'],
                ['Yahoo Finance data', 'Split- and dividend-adjusted daily bars, cached per request window.'],
              ].map(([t, d], i) => (
                <li key={t} className="card p-4 relative">
                  <span className="font-mono text-xs text-blue-400">0{i + 1}</span>
                  <p className="mt-1 font-semibold text-white">{t}</p>
                  <p className="mt-1 text-gray-400 leading-relaxed">{d}</p>
                </li>
              ))}
            </ol>
            <ul className="mt-6 flex flex-wrap gap-2" aria-label="Tech stack">
              {STACK.map((t) => (
                <li key={t} className="text-xs font-mono text-gray-300 bg-gray-900 border border-gray-800 rounded-md px-2.5 py-1">{t}</li>
              ))}
            </ul>
          </div>
        </section>

        <section className="border-t border-gray-900">
          <div className="max-w-6xl mx-auto px-5 py-16 text-center">
            <h2 className="text-2xl sm:text-3xl font-bold text-white">See it on a real chart.</h2>
            <p className="mt-2 text-gray-400">The demo runs a sample backtest the moment it opens.</p>
            <DemoButton className="mt-6" />
          </div>
        </section>
      </main>

      <footer className="border-t border-gray-900">
        <div className="max-w-6xl mx-auto px-5 py-8 flex flex-col sm:flex-row gap-3 justify-between text-xs text-gray-500">
          <p>Built by Tutu Mtetwa · For research and education, not investment advice.</p>
          <p className="flex gap-4">
            <a className="hover:text-gray-300" href={GITHUB_URL} target="_blank" rel="noreferrer">GitHub</a>
            <a className="hover:text-gray-300" href="https://www.linkedin.com/in/tutu-mtetwa" target="_blank" rel="noreferrer">LinkedIn</a>
            <a className="hover:text-gray-300" href="https://tutumtetwa.com" target="_blank" rel="noreferrer">Portfolio</a>
            <Link className="hover:text-gray-300" to="/legal">Privacy & terms</Link>
          </p>
        </div>
      </footer>
    </div>
  )
}
