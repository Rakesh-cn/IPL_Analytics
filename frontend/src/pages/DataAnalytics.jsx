import { Area, AreaChart, Bar, BarChart, CartesianGrid, Line, LineChart, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ReferenceLine } from 'recharts'
import { BarChart3, Database, Flag, Trophy, TrendingDown, TrendingUp, Zap } from 'lucide-react'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { ChartCard, COLORS, DatasetMissing, ErrorBox, Loading, PageHeader, StatCard, short } from '../components/ui'

const Grid = <CartesianGrid strokeDasharray="3 3" />

export default function DataAnalytics() {
  const ov = useApi(api.overview, [])
  const tm = useApi(api.teamAnalytics, [])
  const md = useApi(api.modelAnalytics, [])
  if (ov.loading || tm.loading || md.loading) return <Loading />
  if (ov.error || tm.error || md.error) return <ErrorBox message={ov.error || tm.error || md.error} onRetry={() => { ov.reload(); tm.reload(); md.reload() }} />
  if (!ov.data.dataset_available) return <><PageHeader title="Data Analytics" /><DatasetMissing message={ov.data.message} /></>
  const { stats: s, charts: c } = ov.data
  const t = tm.data
  const tshort = (arr, k) => arr.map((r) => ({ ...r, label: short(r.team) }))
  const m = md.data
  return (
    <>
      <PageHeader title="Data Analytics" subtitle={`Computed from the cleaned IPL dataset (${s.raw_rows.toLocaleString()} raw rows → ${s.total_records.toLocaleString()} usable rows: 8 consistent teams, overs ≥ 5).`} />
      <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard icon={Database} label="Total records" value={s.total_records.toLocaleString()} tone="blue" />
        <StatCard icon={Trophy} label="Matches" value={s.total_matches ?? '—'} />
        <StatCard icon={Flag} label="Teams" value={s.teams} tone="purple" />
        <StatCard icon={BarChart3} label="Avg / min / max score" value={`${s.avg_score}`} hint={`${s.min_score} / ${s.max_score}`} tone="amber" />
        <StatCard icon={TrendingDown} label="Avg wickets" value={s.avg_wickets} tone="red" />
        <StatCard icon={TrendingUp} label="Avg runs" value={s.avg_runs} />
        <StatCard icon={Zap} label="Avg runs, last 5 overs" value={s.avg_runs_last_5} tone="blue" />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="1. Score distribution" subtitle="Final first-innings totals (innings per 10-run band)"><BarChart data={c.score_distribution}>{Grid}<XAxis dataKey="range" fontSize={10} interval={1} /><YAxis fontSize={11} /><Tooltip /><Bar dataKey="count" fill={COLORS[0]} radius={[4, 4, 0, 0]} /></BarChart></ChartCard>
        <ChartCard title="2. Runs vs overs" subtitle="Average runs scored at each over"><AreaChart data={c.runs_vs_overs}>{Grid}<XAxis dataKey="over" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><Area dataKey="avg_runs" stroke={COLORS[1]} fill="#bfdbfe" /></AreaChart></ChartCard>
        <ChartCard title="3. Wickets vs overs" subtitle="Average wickets fallen at each over"><LineChart data={c.wickets_vs_overs}>{Grid}<XAxis dataKey="over" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><Line dataKey="avg_wickets" stroke={COLORS[3]} strokeWidth={2} dot={false} /></LineChart></ChartCard>
        <ChartCard title="4. Runs in last 5 overs vs final score" subtitle="Average final score by last-5-over runs (10-run bins)"><LineChart data={c.last5_runs_vs_total}>{Grid}<XAxis dataKey="runs_last_5" fontSize={11} /><YAxis domain={['dataMin - 10', 'dataMax + 10']} fontSize={11} /><Tooltip /><Line dataKey="avg_total" stroke={COLORS[0]} strokeWidth={2} /></LineChart></ChartCard>
        <ChartCard title="5. Wickets in last 5 overs vs final score" subtitle="Average final score by wickets lost in the last 5 overs"><BarChart data={c.last5_wickets_vs_total}>{Grid}<XAxis dataKey="wickets_last_5" fontSize={11} /><YAxis domain={[0, 'dataMax + 20']} fontSize={11} /><Tooltip /><Bar dataKey="avg_total" fill={COLORS[4]} radius={[4, 4, 0, 0]} /></BarChart></ChartCard>
        <ChartCard title="6. Team-wise average score" subtitle="Average first-innings total per batting team"><BarChart data={tshort(t.team_avg_score)}>{Grid}<XAxis dataKey="label" fontSize={11} /><YAxis domain={[0, 'dataMax + 20']} fontSize={11} /><Tooltip /><ReferenceLine y={t.overall_avg_score} stroke="#94a3b8" strokeDasharray="4 4" /><Bar dataKey="avg_score" fill={COLORS[2]} radius={[4, 4, 0, 0]} /></BarChart></ChartCard>
        <ChartCard title="7. Batting team performance" subtitle="Highest and lowest first-innings total"><BarChart data={tshort(t.batting_performance)}>{Grid}<XAxis dataKey="label" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><Bar dataKey="highest" fill={COLORS[0]} radius={[4, 4, 0, 0]} /><Bar dataKey="lowest" fill={COLORS[3]} radius={[4, 4, 0, 0]} /></BarChart></ChartCard>
        <ChartCard title="8. Bowling team impact" subtitle="Runs conceded vs league average (negative = tighter bowling)"><BarChart data={tshort(t.bowling_impact)}>{Grid}<XAxis dataKey="label" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><ReferenceLine y={0} stroke="#475569" /><Bar dataKey="vs_overall" fill={COLORS[5]} radius={[4, 4, 0, 0]} /></BarChart></ChartCard>
        {m.available && <ChartCard title="9. Model comparison (R²)" subtitle="Held-out matches"><BarChart data={m.models}>{Grid}<XAxis dataKey="model" fontSize={9} interval={0} angle={-15} height={50} /><YAxis fontSize={11} /><Tooltip /><Bar dataKey="r2" fill={COLORS[1]} radius={[4, 4, 0, 0]} /></BarChart></ChartCard>}
        {m.available && <ChartCard title="10. Random Forest feature importance" subtitle="Grouped (both team encodings combined)"><BarChart data={m.feature_importance_grouped} layout="vertical" margin={{ left: 40 }}>{Grid}<XAxis type="number" fontSize={11} /><YAxis type="category" dataKey="feature" fontSize={11} width={100} /><Tooltip /><Bar dataKey="importance" fill={COLORS[0]} radius={[0, 4, 4, 0]} /></BarChart></ChartCard>}
      </div>
      {!m.available && <div className="mt-4"><ErrorBox message="Model comparison and feature importance appear after training: python -m ml.train_model" /></div>}
    </>
  )
}
