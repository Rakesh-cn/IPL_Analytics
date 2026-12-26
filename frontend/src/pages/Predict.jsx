import { useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, Loader2, RotateCcw, Save, Trophy } from 'lucide-react'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { useToast } from '../hooks/useToast.jsx'
import { validateScenario, toPayload } from '../lib/validate'
import ScenarioForm, { EMPTY } from '../components/ScenarioForm'
import { ErrorBox, Gauge, Loading, PageHeader } from '../components/ui'

function Metric({ label, value, sub }) {
  return <div className="rounded-xl bg-slate-50 p-3"><div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</div><div className="text-xl font-bold text-ink">{value}</div>{sub && <div className="text-xs text-slate-400">{sub}</div>}</div>
}

export function ResultCard({ result, onSave, onReset, saving, saved }) {
  return (
    <div className="card overflow-hidden">
      <div className="bg-gradient-to-br from-pitch-900 to-pitch-600 p-6 text-center text-white">
        <div className="text-xs font-semibold uppercase tracking-[0.25em] text-green-200">Predicted final score</div>
        <div className="mt-1 font-display text-7xl font-bold">{result.predicted_score}<span className="ml-2 text-2xl font-semibold text-green-200">Runs</span></div>
        <div className="mt-1 text-sm text-green-100">Estimated range: <b>{result.range_low} – {result.range_high}</b></div>
      </div>
      <div className="p-5">
        <Gauge value={result.predicted_score} />
        <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-3">
          <Metric label="Current score" value={result.current_score} />
          <Metric label="Overs" value={result.current_overs} />
          <Metric label="Current run rate" value={result.current_run_rate} />
          <Metric label="Projected run rate" value={result.projected_run_rate} sub="predicted ÷ 20 overs" />
          <Metric label="Expected remaining runs" value={result.expected_remaining_runs} sub={result.required_rate_from_now != null ? `${result.required_rate_from_now} per over` : ''} />
          <Metric label="Run-rate projection" value={result.naive_run_rate_projection} sub="naive baseline, not the model" />
        </div>
        <p className="mt-4 rounded-lg bg-amber-50 p-3 text-xs text-amber-800"><b>Range basis:</b> {result.range_basis}. {result.disclaimer}</p>
        <div className="mt-4 flex flex-wrap gap-3">
          <button className="btn-primary" onClick={onSave} disabled={saving || saved}>{saving ? <Loader2 className="animate-spin" size={16} /> : <Save size={16} />}{saved ? 'Saved ✓' : 'Save Prediction'}</button>
          <button className="btn-ghost" onClick={onReset}><RotateCcw size={16} />Try Another Prediction</button>
          {saved && <Link to="/history" className="btn-ghost">View history</Link>}
        </div>
      </div>
    </div>
  )
}

export default function Predict() {
  const toast = useToast()
  const teams = useApi(api.teams, [])
  const [values, setValues] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState(false)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [result, setResult] = useState(null)
  const [apiError, setApiError] = useState(null)

  const submit = async (e) => {
    e.preventDefault()
    const errs = validateScenario(values); setErrors(errs); setApiError(null)
    if (Object.keys(errs).length) { toast('Please fix the highlighted fields', 'error'); return }
    setBusy(true); setSaved(false)
    try { setResult(await api.predict(toPayload(values))) }
    catch (err) { setResult(null); setApiError(err.message); toast(err.message, 'error') }
    finally { setBusy(false) }
  }
  const save = async () => {
    setSaving(true)
    try { await api.saveHistory({ ...toPayload(values), predicted_score: result.predicted_score }); setSaved(true); toast('Prediction saved to history') }
    catch (err) { toast(err.message, 'error') } finally { setSaving(false) }
  }
  const reset = () => { setValues(EMPTY); setResult(null); setErrors({}); setSaved(false); setApiError(null) }

  if (teams.loading) return <Loading />
  if (teams.error) return <ErrorBox message={teams.error} onRetry={teams.reload} />
  return (
    <>
      <PageHeader title="IPL Score Prediction" subtitle="Enter the match situation (after at least 5 overs). The backend Random Forest model predicts the final first-innings score." />
      <div className="grid gap-6 lg:grid-cols-5">
        <form onSubmit={submit} className="card p-5 lg:col-span-2" noValidate>
          <ScenarioForm values={values} onChange={setValues} teams={teams.data} errors={errors} disabled={busy} />
          <button className="btn-primary mt-5 w-full py-3" disabled={busy}>{busy ? <><Loader2 className="animate-spin" size={16} />Predicting…</> : <><Trophy size={16} />Predict Final Score</>}</button>
          <p className="mt-3 text-xs text-slate-400">Overs use cricket notation: 12.3 means 12 overs and 3 balls.</p>
        </form>
        <div className="lg:col-span-3">
          {apiError && <ErrorBox message={apiError} />}
          {result ? <ResultCard result={result} onSave={save} onReset={reset} saving={saving} saved={saved} />
            : !apiError && <div className="card flex h-full min-h-64 flex-col items-center justify-center gap-2 p-8 text-center text-slate-400"><Trophy size={40} /><p>Your prediction will appear here.</p></div>}
        </div>
      </div>
    </>
  )
}
