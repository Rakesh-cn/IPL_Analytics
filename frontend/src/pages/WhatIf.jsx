import { useEffect, useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, LabelList, Legend, Tooltip, XAxis, YAxis } from 'recharts'
import { ArrowDown, ArrowUp, Copy, Loader2 } from 'lucide-react'
import { api } from '../services/api'
import { useApi, useDebounced } from '../hooks/useApi'
import { validateScenario, toPayload } from '../lib/validate'
import ScenarioForm from '../components/ScenarioForm'
import { ChartCard, ErrorBox, Loading, PageHeader } from '../components/ui'

const A0 = { batting_team: 'Mumbai Indians', bowling_team: 'Kings XI Punjab', overs: '10', runs: '75', wickets: '2', runs_last_5: '38', wickets_last_5: '1' }
const B0 = { ...A0, runs: '90', runs_last_5: '45' }

export default function WhatIf() {
  const teams = useApi(api.teams, [])
  const [a, setA] = useState(A0)
  const [b, setB] = useState(B0)
  const [res, setRes] = useState(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)
  const ea = useMemo(() => validateScenario(a), [a])
  const eb = useMemo(() => validateScenario(b), [b])
  const valid = !Object.keys(ea).length && !Object.keys(eb).length
  const key = useDebounced(JSON.stringify([a, b]), 400)

  useEffect(() => {
    if (!valid) return
    let live = true
    setBusy(true); setErr(null)
    api.compare(toPayload(a), toPayload(b)).then((r) => live && setRes(r)).catch((e) => live && (setErr(e.message), setRes(null))).finally(() => live && setBusy(false))
    return () => { live = false }
  }, [key]) // eslint-disable-line react-hooks/exhaustive-deps

  const onA = (v) => setA(v)
  if (teams.loading) return <Loading />
  if (teams.error) return <ErrorBox message={teams.error} onRetry={teams.reload} />
  const chart = res && [{ name: 'Predicted final score', 'Scenario A': res.scenario_a.predicted_score, 'Scenario B': res.scenario_b.predicted_score }]
  const diff = res?.difference

  return (
    <>
      <PageHeader title="What-If Prediction" subtitle="Change the match situation in Scenario B and watch the predicted final score update instantly (each scenario is a real call to the trained model)." />
      <div className="grid gap-6 xl:grid-cols-2">
        {[['A', 'Current scenario', a, onA, ea], ['B', 'Modified scenario', b, setB, eb]].map(([id, title, v, set, e]) => (
          <div key={id} className="card p-5">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="font-semibold text-ink"><span className={`mr-2 rounded-md px-2 py-0.5 text-white ${id === 'A' ? 'bg-blue-600' : 'bg-pitch-600'}`}>{id}</span>{title}</h3>
              {id === 'B' && <button className="btn-ghost" onClick={() => setB({ ...a })}><Copy size={14} />Copy from A</button>}
            </div>
            <ScenarioForm values={v} onChange={set} teams={teams.data} errors={e} compact />
            {res && valid && <div className="mt-4 rounded-xl bg-slate-50 p-3 text-center"><div className="text-xs uppercase text-slate-500">Predicted final score</div><div className="text-3xl font-bold text-ink">{res[`scenario_${id.toLowerCase()}`].predicted_score}</div><div className="text-xs text-slate-400">range {res[`scenario_${id.toLowerCase()}`].range_low}–{res[`scenario_${id.toLowerCase()}`].range_high}</div></div>}
          </div>
        ))}
      </div>
      <div className="mt-6">
        {!valid && <ErrorBox message="Fix the highlighted fields in both scenarios to see the comparison." />}
        {err && <ErrorBox message={err} />}
        {busy && <div className="flex items-center gap-2 text-sm text-slate-500"><Loader2 className="animate-spin" size={16} />Calculating…</div>}
        {res && valid && (
          <div className="grid gap-4 lg:grid-cols-3">
            <div className="card flex flex-col items-center justify-center p-6 text-center">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Effect of the change (B − A)</div>
              <div className={`mt-2 flex items-center gap-2 font-display text-6xl font-bold ${diff > 0 ? 'text-green-600' : diff < 0 ? 'text-red-600' : 'text-slate-500'}`}>{diff > 0 ? <ArrowUp /> : diff < 0 ? <ArrowDown /> : null}{diff > 0 ? '+' : ''}{diff}</div>
              <div className="text-sm text-slate-500">runs in predicted final score</div>
            </div>
            <div className="lg:col-span-2">
              <ChartCard title="Current vs modified scenario" subtitle="Predicted final first-innings score">
                <BarChart data={chart}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis domain={[0, 'dataMax + 30']} /><Tooltip /><Legend />
                  <Bar dataKey="Scenario A" fill="#2563eb" radius={[6, 6, 0, 0]}><LabelList dataKey="Scenario A" position="top" /></Bar>
                  <Bar dataKey="Scenario B" fill="#16a34a" radius={[6, 6, 0, 0]}><LabelList dataKey="Scenario B" position="top" /></Bar>
                </BarChart>
              </ChartCard>
            </div>
          </div>
        )}
      </div>
    </>
  )
}
