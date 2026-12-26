import { AlertTriangle, Database, Loader2, RefreshCw } from 'lucide-react'
import { ResponsiveContainer } from 'recharts'

export const COLORS = ['#16a34a', '#2563eb', '#f59e0b', '#dc2626', '#7c3aed', '#0891b2', '#db2777', '#65a30d', '#ea580c', '#475569']
export const short = (t = '') => ({ 'Chennai Super Kings': 'CSK', 'Delhi Daredevils': 'DD', 'Kings XI Punjab': 'KXIP', 'Kolkata Knight Riders': 'KKR', 'Mumbai Indians': 'MI', 'Rajasthan Royals': 'RR', 'Royal Challengers Bangalore': 'RCB', 'Sunrisers Hyderabad': 'SRH' }[t] || t)

export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="font-display text-3xl font-bold tracking-tight text-ink">{title}</h1>
        {subtitle && <p className="mt-1 max-w-2xl text-sm text-slate-500">{subtitle}</p>}
      </div>
      <div className="flex gap-2">{children}</div>
    </div>
  )
}

export function StatCard({ icon: Icon, label, value, hint, tone = 'green' }) {
  const tones = { green: 'bg-green-100 text-green-700', blue: 'bg-blue-100 text-blue-700', amber: 'bg-amber-100 text-amber-700', purple: 'bg-purple-100 text-purple-700', red: 'bg-red-100 text-red-700' }
  return (
    <div className="card flex items-center gap-4 p-4">
      {Icon && <div className={`rounded-xl p-3 ${tones[tone]}`}><Icon size={22} /></div>}
      <div className="min-w-0">
        <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</div>
        <div className="truncate text-2xl font-bold text-ink">{value ?? '—'}</div>
        {hint && <div className="truncate text-xs text-slate-400">{hint}</div>}
      </div>
    </div>
  )
}

export function Loading({ text = 'Loading…' }) {
  return <div className="flex items-center justify-center gap-2 py-16 text-slate-500"><Loader2 className="animate-spin" size={20} />{text}</div>
}

export function ErrorBox({ message, onRetry }) {
  return (
    <div className="card flex flex-wrap items-center gap-3 border-red-200 bg-red-50 p-4 text-sm text-red-800" role="alert">
      <AlertTriangle size={20} /><span className="flex-1">{message}</span>
      {onRetry && <button className="btn-ghost" onClick={onRetry}><RefreshCw size={14} />Retry</button>}
    </div>
  )
}

export function EmptyState({ icon: Icon = Database, title, children }) {
  return (
    <div className="card flex flex-col items-center gap-2 p-10 text-center">
      <div className="rounded-full bg-slate-100 p-4 text-slate-400"><Icon size={28} /></div>
      <h3 className="text-lg font-semibold text-ink">{title}</h3>
      <div className="max-w-xl text-sm text-slate-500">{children}</div>
    </div>
  )
}

export function ChartCard({ title, subtitle, height = 260, children }) {
  return (
    <div className="card p-4">
      <h3 className="font-semibold text-ink">{title}</h3>
      {subtitle && <p className="mb-2 text-xs text-slate-500">{subtitle}</p>}
      <div style={{ height }} className="mt-2"><ResponsiveContainer width="100%" height="100%">{children}</ResponsiveContainer></div>
    </div>
  )
}

export const DatasetMissing = ({ message }) => (
  <EmptyState title="Training dataset not found">
    <p>{message || 'The original IPL ball-by-ball CSV used by the notebook is required.'}</p>
    <p className="mt-2">Place it at <code className="rounded bg-slate-100 px-1">data/ipl_data.csv</code>, then run <code className="rounded bg-slate-100 px-1">python -m ml.train_model</code>.</p>
  </EmptyState>
)

export function Field({ label, error, children }) {
  return <div><label className="label">{label}</label>{children}{error && <p className="mt-1 text-xs text-red-600">{error}</p>}</div>
}

/** Semi-circular gauge: where the predicted score sits between 0 and 250 runs. */
export function Gauge({ value, min = 0, max = 250 }) {
  const pct = Math.max(0, Math.min(1, (value - min) / (max - min)))
  const r = 80, c = Math.PI * r
  return (
    <svg viewBox="0 0 200 115" className="mx-auto w-full max-w-xs" role="img" aria-label={`Predicted score ${value} on a scale of ${min} to ${max}`}>
      <path d="M20 100 A80 80 0 0 1 180 100" fill="none" stroke="#e2e8f0" strokeWidth="14" strokeLinecap="round" />
      <path d="M20 100 A80 80 0 0 1 180 100" fill="none" stroke="#16a34a" strokeWidth="14" strokeLinecap="round" strokeDasharray={`${c * pct} ${c}`} />
      <text x="20" y="114" fontSize="9" fill="#64748b" textAnchor="middle">{min}</text>
      <text x="180" y="114" fontSize="9" fill="#64748b" textAnchor="middle">{max}</text>
      <text x="100" y="92" fontSize="30" fontWeight="700" fill="#0f172a" textAnchor="middle">{value}</text>
    </svg>
  )
}
