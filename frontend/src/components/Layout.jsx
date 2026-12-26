import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { BarChart3, Brain, FlaskConical, History, Home, Info, Menu, Search, Trophy, Users, X } from 'lucide-react'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'

const NAV = [
  ['/', 'Dashboard', Home], ['/predict', 'Score Prediction', Trophy], ['/what-if', 'What-If Prediction', FlaskConical],
  ['/players', 'Player Analytics', Users], ['/player-search', 'Player Search', Search], ['/analytics', 'Data Analytics', BarChart3],
  ['/models', 'Model Performance', Brain], ['/history', 'Prediction History', History], ['/about', 'About Project', Info],
]

function ApiStatus() {
  const { data, error, loading } = useApi(api.health, [])
  const ok = data?.status === 'ok'
  const label = loading ? 'Checking API…' : error ? 'API offline' : data.model_loaded ? 'API online · model ready' : 'API online · model not trained'
  const color = error ? 'bg-red-500' : ok && data.model_loaded ? 'bg-green-500' : 'bg-amber-500'
  return <span className="hidden items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-600 sm:inline-flex"><i className={`h-2 w-2 rounded-full ${color}`} />{label}</span>
}

export default function Layout() {
  const [open, setOpen] = useState(false)
  const links = (
    <nav className="flex flex-col gap-1 p-3">
      {NAV.map(([to, label, Icon]) => (
        <NavLink key={to} to={to} end={to === '/'} onClick={() => setOpen(false)}
          className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${isActive ? 'bg-white text-pitch-900 shadow' : 'text-green-100 hover:bg-white/10'}`}>
          <Icon size={18} />{label}
        </NavLink>
      ))}
    </nav>
  )
  const brand = (
    <div className="flex items-center gap-3 border-b border-white/10 p-4 text-white">
      <div className="rounded-xl bg-gold p-2 text-pitch-900"><Trophy size={20} /></div>
      <div><div className="font-display text-xl font-bold leading-none">IPL ANALYTICS</div><div className="text-[11px] text-green-200">Score Prediction · Player Insights</div></div>
    </div>
  )
  return (
    <div className="min-h-screen lg:pl-64">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 bg-gradient-to-b from-pitch-900 to-pitch-600 lg:block">{brand}{links}</aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-black/50" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-64 bg-gradient-to-b from-pitch-900 to-pitch-600">
            <button className="absolute right-3 top-4 text-white" onClick={() => setOpen(false)} aria-label="Close menu"><X /></button>{brand}{links}
          </aside>
        </div>
      )}
      <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white/90 px-4 py-3 backdrop-blur">
        <div className="flex items-center gap-3">
          <button className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu /></button>
          <span className="font-display text-lg font-bold text-ink">AI-Based IPL First-Innings Score Prediction</span>
        </div>
        <ApiStatus />
      </header>
      <main className="mx-auto max-w-7xl p-4 sm:p-6"><Outlet /></main>
    </div>
  )
}
