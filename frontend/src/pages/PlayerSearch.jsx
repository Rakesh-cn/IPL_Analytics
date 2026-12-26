import { useEffect, useState } from 'react'
import { ChevronLeft, ChevronRight, GitCompare, Search, UserRound, X } from 'lucide-react'
import { api } from '../services/api'
import { useApi, useDebounced } from '../hooks/useApi'
import { EmptyState, ErrorBox, Loading, PageHeader } from '../components/ui'

const show = (v) => v ?? <span className="text-slate-400">Unknown</span>
const fmtDob = (d) => (d ? new Date(d + 'T00:00').toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : null)

function Detail({ p, onClose }) {
  const rows = [['Date of birth', fmtDob(p.dob)], ['Age', p.age], ['Batting hand', p.batting_hand], ['Bowling skill', p.bowling_skill], ['Bowling type (derived)', p.bowling_category], ['Country', p.country]]
  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/50 p-4" onClick={onClose}>
      <div className="card w-full max-w-md p-6" onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-start justify-between"><div className="flex items-center gap-3"><div className="rounded-full bg-green-100 p-3 text-green-700"><UserRound /></div><h2 className="text-xl font-bold text-ink">{p.name}</h2></div><button onClick={onClose} aria-label="Close"><X /></button></div>
        <dl className="divide-y divide-slate-100">{rows.map(([k, v]) => <div key={k} className="flex justify-between py-2 text-sm"><dt className="text-slate-500">{k}</dt><dd className="font-medium">{show(v)}</dd></div>)}</dl>
        <p className="mt-4 text-xs text-slate-400">The source file contains profile fields only; no match statistics are shown because none were provided.</p>
      </div>
    </div>
  )
}

function Compare({ names, onClear }) {
  const { data, loading, error } = useApi(() => api.comparePlayers(names), [names.join('|')])
  const rows = [['Date of birth', (p) => fmtDob(p.dob)], ['Age', (p) => p.age], ['Batting hand', (p) => p.batting_hand], ['Bowling skill', (p) => p.bowling_skill], ['Bowling type', (p) => p.bowling_category], ['Country', (p) => p.country]]
  return (
    <div className="card mb-6 overflow-x-auto p-4">
      <div className="mb-3 flex items-center justify-between"><h3 className="flex items-center gap-2 font-semibold text-ink"><GitCompare size={18} />Player comparison</h3><button className="btn-ghost" onClick={onClear}>Clear</button></div>
      {loading ? <Loading /> : error ? <ErrorBox message={error} /> : (
        <table className="w-full text-left"><thead><tr><th className="th" />{data.map((p) => <th key={p.name} className="th text-ink">{p.name}</th>)}</tr></thead>
          <tbody className="divide-y divide-slate-100">{rows.map(([label, fn]) => <tr key={label}><td className="td font-medium text-slate-500">{label}</td>{data.map((p) => <td key={p.name} className="td">{show(fn(p))}</td>)}</tr>)}</tbody></table>
      )}
    </div>
  )
}

export default function PlayerSearch() {
  const filters = useApi(api.playerFilters, [])
  const [q, setQ] = useState(''); const [country, setCountry] = useState(''); const [hand, setHand] = useState(''); const [skill, setSkill] = useState('')
  const [page, setPage] = useState(1); const [selected, setSelected] = useState([]); const [detail, setDetail] = useState(null); const [showCmp, setShowCmp] = useState(false)
  const dq = useDebounced(q, 300)
  useEffect(() => setPage(1), [dq, country, hand, skill])
  const list = useApi(() => api.players({ search: dq || undefined, country: country || undefined, batting_hand: hand || undefined, bowling_skill: skill || undefined, page, page_size: 20 }), [dq, country, hand, skill, page])
  const toggle = (name) => setSelected((s) => (s.includes(name) ? s.filter((n) => n !== name) : s.length < 4 ? [...s, name] : s))
  const pages = list.data ? Math.max(1, Math.ceil(list.data.total / list.data.page_size)) : 1
  const f = filters.data
  const opt = (arr) => [...(arr || []), 'Unknown'].map((o) => <option key={o}>{o}</option>)

  return (
    <>
      <PageHeader title="Player Search" subtitle="Search the player database, filter by country, batting hand and bowling skill, and compare up to four players." />
      {showCmp && selected.length >= 2 && <Compare names={selected} onClear={() => { setShowCmp(false); setSelected([]) }} />}
      <div className="card mb-4 grid gap-3 p-4 md:grid-cols-4">
        <div className="relative md:col-span-1"><Search className="absolute left-3 top-2.5 text-slate-400" size={16} /><input className="input pl-9" placeholder="Search by name…" value={q} onChange={(e) => setQ(e.target.value)} maxLength={100} /></div>
        <select className="input" value={country} onChange={(e) => setCountry(e.target.value)}><option value="">All countries</option>{opt(f?.countries)}</select>
        <select className="input" value={hand} onChange={(e) => setHand(e.target.value)}><option value="">All batting hands</option>{opt(f?.batting_hands)}</select>
        <select className="input" value={skill} onChange={(e) => setSkill(e.target.value)}><option value="">All bowling skills</option>{opt(f?.bowling_skills)}</select>
      </div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-sm text-slate-500">
        <span>{list.data ? `${list.data.total} player${list.data.total === 1 ? '' : 's'} found` : ''}</span>
        <div className="flex items-center gap-2"><span>{selected.length}/4 selected</span><button className="btn-primary" disabled={selected.length < 2} onClick={() => setShowCmp(true)}><GitCompare size={14} />Compare</button></div>
      </div>
      {list.loading ? <Loading /> : list.error ? <ErrorBox message={list.error} onRetry={list.reload} /> : list.data.items.length === 0 ? (
        <EmptyState icon={Search} title="No players match your search">Try a different name or clear some filters.</EmptyState>
      ) : (
        <div className="card overflow-x-auto"><table className="w-full">
          <thead className="bg-slate-50"><tr><th className="th w-10" /><th className="th">Player</th><th className="th">DOB</th><th className="th">Age</th><th className="th">Batting</th><th className="th">Bowling skill</th><th className="th">Country</th></tr></thead>
          <tbody className="divide-y divide-slate-100">{list.data.items.map((p) => (
            <tr key={p.name} className="cursor-pointer hover:bg-green-50/50" onClick={() => setDetail(p)}>
              <td className="td" onClick={(e) => e.stopPropagation()}><input type="checkbox" checked={selected.includes(p.name)} onChange={() => toggle(p.name)} aria-label={`Select ${p.name}`} /></td>
              <td className="td font-medium text-ink">{p.name}</td><td className="td">{show(fmtDob(p.dob))}</td><td className="td">{show(p.age)}</td><td className="td">{show(p.batting_hand)}</td><td className="td">{show(p.bowling_skill)}</td><td className="td">{show(p.country)}</td>
            </tr>))}</tbody></table>
          <div className="flex items-center justify-between border-t border-slate-100 p-3 text-sm">
            <button className="btn-ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}><ChevronLeft size={16} />Prev</button>
            <span>Page {page} of {pages}</span>
            <button className="btn-ghost" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next<ChevronRight size={16} /></button>
          </div>
        </div>
      )}
      {detail && <Detail p={detail} onClose={() => setDetail(null)} />}
    </>
  )
}
