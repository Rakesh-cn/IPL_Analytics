import { useState } from 'react'
import { History, Search, Trash2 } from 'lucide-react'
import { api } from '../services/api'
import { useApi, useDebounced } from '../hooks/useApi'
import { useToast } from '../hooks/useToast.jsx'
import { EmptyState, ErrorBox, Loading, PageHeader } from '../components/ui'

export default function HistoryPage() {
  const toast = useToast()
  const teams = useApi(api.teams, [])
  const [q, setQ] = useState(''); const [team, setTeam] = useState('')
  const dq = useDebounced(q, 300)
  const { data, loading, error, reload } = useApi(() => api.history({ search: dq || undefined, team: team || undefined }), [dq, team])
  const del = async (id) => { try { await api.deleteHistory(id); toast(`Prediction #${id} deleted`); reload() } catch (e) { toast(e.message, 'error') } }
  const clear = async () => {
    if (!window.confirm('Delete ALL saved predictions? This cannot be undone.')) return
    try { await api.clearHistory(); toast('History cleared'); reload() } catch (e) { toast(e.message, 'error') }
  }
  const when = (s) => (s ? new Date(s.endsWith('Z') ? s : s + 'Z').toLocaleString() : '—')
  return (
    <>
      <PageHeader title="Prediction History" subtitle="Predictions you saved from the Score Prediction page.">
        <button className="btn-danger" onClick={clear} disabled={!data?.length}><Trash2 size={16} />Clear history</button>
      </PageHeader>
      <div className="card mb-4 grid gap-3 p-4 md:grid-cols-2">
        <div className="relative"><Search className="absolute left-3 top-2.5 text-slate-400" size={16} /><input className="input pl-9" placeholder="Search team, ID or predicted score…" value={q} onChange={(e) => setQ(e.target.value)} /></div>
        <select className="input" value={team} onChange={(e) => setTeam(e.target.value)}><option value="">All teams</option>{(teams.data || []).map((t) => <option key={t}>{t}</option>)}</select>
      </div>
      {loading ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} /> : data.length === 0 ? (
        <EmptyState icon={History} title="No predictions found">{q || team ? 'No saved prediction matches your filters.' : 'Make a prediction and press “Save Prediction” to see it here.'}</EmptyState>
      ) : (
        <div className="card overflow-x-auto"><table className="w-full">
          <thead className="bg-slate-50"><tr>{['ID', 'Date / time', 'Batting', 'Bowling', 'Overs', 'Runs', 'Wkts', 'Last-5 runs', 'Last-5 wkts', 'Predicted', ''].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
          <tbody className="divide-y divide-slate-100">{data.map((r) => (
            <tr key={r.id} className="hover:bg-slate-50"><td className="td text-slate-500">#{r.id}</td><td className="td whitespace-nowrap">{when(r.created_at)}</td><td className="td font-medium">{r.batting_team}</td><td className="td">{r.bowling_team}</td><td className="td">{r.overs}</td><td className="td">{r.runs}</td><td className="td">{r.wickets}</td><td className="td">{r.runs_last_5}</td><td className="td">{r.wickets_last_5}</td>
              <td className="td"><span className="rounded-lg bg-green-100 px-2 py-1 font-bold text-green-800">{r.predicted_score}</span></td>
              <td className="td"><button className="text-red-600 hover:text-red-800" onClick={() => del(r.id)} aria-label={`Delete prediction ${r.id}`}><Trash2 size={16} /></button></td></tr>))}</tbody></table></div>
      )}
    </>
  )
}
