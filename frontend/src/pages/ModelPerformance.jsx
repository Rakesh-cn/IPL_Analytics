import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis, Legend } from 'recharts'
import { Award, Info } from 'lucide-react'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { ChartCard, COLORS, EmptyState, ErrorBox, Loading, PageHeader } from '../components/ui'

export default function ModelPerformance() {
  const { data: m, loading, error, reload } = useApi(api.modelAnalytics, [])
  if (loading) return <Loading />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  if (!m.available) return <><PageHeader title="Model Performance" /><EmptyState title="Model not trained yet">{m.message}</EmptyState></>
  const best = m.best_model_by_r2
  const n = (v, d = 3) => Number(v).toFixed(d)
  return (
    <>
      <PageHeader title="Model Performance" subtitle="All figures were computed by ml/train_model.py on matches the models never saw during training." />
      <div className="card mb-6 flex flex-wrap items-start gap-3 border-green-200 bg-green-50 p-4 text-sm text-green-900">
        <Award className="mt-0.5" size={20} />
        <div>
          <b>Deployed model: {m.deployed_model}.</b> Best R² in this run: <b>{best}</b>
          {best !== m.deployed_model && ' — Random Forest is still deployed as per the project specification; see the table.'}
          <div className="mt-1 text-green-800">Split: <b>{m.dataset.split_strategy}</b> ({m.dataset.train_rows.toLocaleString()} train / {m.dataset.test_rows.toLocaleString()} test rows, random_state {m.dataset.random_state}) · trained {new Date(m.trained_at).toLocaleString()} · scikit-learn {m.sklearn_version}</div>
        </div>
      </div>
      <div className="card mb-6 overflow-x-auto">
        <table className="w-full"><thead className="bg-slate-50"><tr>{['Model', 'R² (test)', 'MAE', 'MSE', 'RMSE', 'R² (train)', 'Fit time (s)'].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
          <tbody className="divide-y divide-slate-100">{m.models.map((r) => (
            <tr key={r.model} className={r.model === m.deployed_model ? 'bg-green-50' : ''}>
              <td className="td font-medium">{r.model}{r.model === m.deployed_model && <span className="ml-2 rounded-full bg-green-600 px-2 py-0.5 text-[10px] font-bold uppercase text-white">Deployed</span>}{r.model === best && <span className="ml-1 rounded-full bg-amber-500 px-2 py-0.5 text-[10px] font-bold uppercase text-white">Best R²</span>}</td>
              <td className="td">{n(r.r2)}</td><td className="td">{n(r.mae, 2)}</td><td className="td">{n(r.mse, 1)}</td><td className="td">{n(r.rmse, 2)}</td><td className="td text-slate-500">{n(r.train_r2)}</td><td className="td text-slate-500">{r.fit_seconds}</td>
            </tr>))}</tbody></table>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="R² by model" subtitle="Higher is better"><BarChart data={m.models}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="model" fontSize={9} interval={0} angle={-15} height={55} /><YAxis fontSize={11} /><Tooltip /><Bar dataKey="r2" fill={COLORS[0]} radius={[4, 4, 0, 0]} /></BarChart></ChartCard>
        <ChartCard title="Error by model (runs)" subtitle="Lower is better"><BarChart data={m.models}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="model" fontSize={9} interval={0} angle={-15} height={55} /><YAxis fontSize={11} /><Tooltip /><Legend /><Bar dataKey="mae" fill={COLORS[2]} radius={[4, 4, 0, 0]} /><Bar dataKey="rmse" fill={COLORS[3]} radius={[4, 4, 0, 0]} /></BarChart></ChartCard>
        <ChartCard title="Random Forest feature importance" subtitle="Impurity-based importance (teams grouped)"><BarChart data={m.feature_importance_grouped} layout="vertical" margin={{ left: 40 }}><CartesianGrid strokeDasharray="3 3" /><XAxis type="number" fontSize={11} /><YAxis type="category" dataKey="feature" fontSize={11} width={100} /><Tooltip /><Bar dataKey="importance" fill={COLORS[1]} radius={[0, 4, 4, 0]} /></BarChart></ChartCard>
        <ChartCard title="Random Forest error by stage of innings" subtitle="Prediction error is larger early on, when more overs remain"><BarChart data={m.rmse_by_over_bucket}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="bucket" fontSize={11} label={{ value: 'overs', position: 'insideBottom', offset: -2, fontSize: 11 }} /><YAxis fontSize={11} /><Tooltip /><Legend /><Bar dataKey="mae" fill={COLORS[2]} radius={[4, 4, 0, 0]} /><Bar dataKey="rmse" fill={COLORS[3]} radius={[4, 4, 0, 0]} /></BarChart></ChartCard>
      </div>
      <div className="card mt-6 flex gap-3 p-4 text-sm text-slate-600"><Info size={18} className="mt-0.5 shrink-0" /><p>A large gap between train and test R² indicates over-fitting (typical for unpruned trees). Because ball-by-ball rows of one match are strongly correlated, the data is split <b>by match</b>; a random row split (as in the original notebook) would let the model see the same match in training and testing and report inflated scores.</p></div>
    </>
  )
}
