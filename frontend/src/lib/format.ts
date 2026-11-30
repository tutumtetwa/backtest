export const signedPct = (n: number) => `${n >= 0 ? '+' : ''}${n.toFixed(2)}%`
export const pct = (n: number) => `${n.toFixed(1)}%`
export const money = (n: number) => `$${n.toLocaleString('en-US', { maximumFractionDigits: 0 })}`
export const ratio = (n: number | null | undefined) => (n == null ? '∞' : n.toFixed(2))

export const STRATEGY_NAMES: Record<string, string> = {
  ict_order_block: 'ICT Order Block',
  ict_fvg: 'ICT Fair Value Gap',
  ema_pullback: 'Triple EMA Pullback',
  breakout: 'N-Day Breakout',
  sma_crossover: 'SMA Crossover',
  ema_crossover: 'EMA Crossover',
  rsi_oversold: 'RSI Oversold/Overbought',
  macd: 'MACD',
  bollinger_bands: 'Bollinger Bands',
}

export function greeting(d = new Date()) {
  const h = d.getHours()
  return h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening'
}
