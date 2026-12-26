import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts'
import { BarChart3, Brain, Database, Flag, Target, Trophy, Users, Zap } from 'lucide-react'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { ChartCard, ErrorBox, Loading, PageHeader, StatCard, DatasetMissing, COLORS } from '../components/ui'

export default function Dashboard() {
  const ov = useApi(api.overview, [])
  const pl = useApi(api.playerAnalytics, [])
  if (ov.loading || pl.loading) return <Loading />
  if (ov.error || pl.error) return <ErrorBox message={ov.error || pl.error} onRetry={() => { ov.reload(); pl.reload() }} />
  const { stats, charts, model, dataset_available } = ov.data
  const f = (n) => (n == null ? '—' : Number(n).toLocaleString())

  return (
    <>
      <div className="mb-6 overflow-hidden rounded-3xl bg-gradient-to-br from-pitch-900 via-pitch-600 to-green-500 p-6 text-white shadow-lg sm:p-8">
        <div className="max-w-3xl">
          <span className="rounded-full bg-white/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider">MCA Major Project</span>
          <h1 className="mt-3 font-display text-3xl font-bold leading-tight sm:text-5xl">AI-Based IPL First-Innings Score Prediction and Player Analytics System</h1>
          <p className="mt-3 text-green-50">A Random Forest regression model trained on IPL ball-by-ball data (2008–2017) predicts the final first-innings score from the match situation, alongside a searchable player-profile database.</p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Link to="/predict" className="btn bg-gold text-pitch-900 hover:bg-amber-400"><Zap size={16} />Quick Prediction</Link>
            <Link to="/players" className="btn bg-white/15 text-white hover:bg-white/25"><Users size={16} />Player Analytics</Link>
            <Link to="/analytics" className="btn bg-white/15 text-white hover:bg-white/25"><BarChart3 size={16} />Data Analytics</Link>
          </div>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={Database} label="Dataset records" value={dataset_available ? f(stats.total_records) : 'Not loaded'} hint={dataset_available ? `${f(stats.total_matches)} matches (after cleaning)` : 'ipl_data.csv required'} tone="blue" />
        <StatCard icon={Flag} label="Teams" value={model.teams} hint="Consistent franchises" />
        <StatCard icon={Users} label="Players" value={f(pl.data.total_players)} hint="From the player PDF" tone="purple" />
        <StatCard icon={Brain} label="ML model" value="Random Forest" hint={model.model_trained ? 'Trained' : 'Not trained yet'} tone="amber" />
        <StatCard icon={Target} label="R² (hold-out matches)" value={model.r2 != null ? model.r2.toFixed(3) : 'Not trained'} hint={model.r2 != null ? `Split: ${model.split_strategy}` : 'Run python -m ml.train_model'} />
        <StatCard icon={Target} label="MAE" value={model.mae != null ? `${model.mae.toFixed(1)} runs` : '—'} hint="Mean absolute error" tone="red" />
        <StatCard icon={Target} label="RMSE" value={model.rmse != null ? `${model.rmse.toFixed(1)} runs` : '—'} hint="Root mean squared error" tone="red" />
        <StatCard icon={Trophy} label="Avg first-innings score" value={dataset_available ? stats.avg_score : '—'} hint={dataset_available ? `${stats.min_score}–${stats.max_score} range` : ''} tone="blue" />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        {dataset_available ? (
          <ChartCard title="Final score distribution" subtitle="Number of innings per score band">
            <BarChart data={charts.score_distribution}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="range" fontSize={10} interval={1} /><YAxis fontSize={11} /><Tooltip /><Bar dataKey="count" fill={COLORS[0]} radius={[4, 4, 0, 0]} /></BarChart>
          </ChartCard>
        ) : <DatasetMissing message={ov.data.message} />}
        <ChartCard title="Players by country" subtitle="Top countries in the player dataset">
          <BarChart data={pl.data.by_country.slice(0, 8)} layout="vertical" margin={{ left: 30 }}><CartesianGrid strokeDasharray="3 3" /><XAxis type="number" fontSize={11} /><YAxis type="category" dataKey="name" fontSize={11} width={90} /><Tooltip /><Bar dataKey="count" fill={COLORS[1]} radius={[0, 4, 4, 0]} /></BarChart>
        </ChartCard>
      </div>
    </>
  )
}
