import { Field } from './ui'

const NUM = [
  ['overs', 'Current Overs', '0.1', 'e.g. 12.3'], ['runs', 'Current Runs', '1', 'e.g. 92'], ['wickets', 'Current Wickets', '1', '0 - 10'],
  ['runs_last_5', 'Runs in Last 5 Overs', '1', 'e.g. 45'], ['wickets_last_5', 'Wickets in Last 5 Overs', '1', '0 - 10'],
]

export default function ScenarioForm({ values, onChange, teams, errors = {}, disabled, compact }) {
  const set = (k, v) => onChange({ ...values, [k]: v })
  const cls = (k) => `input ${errors[k] ? 'input-err' : ''}`
  return (
    <div className={`grid gap-4 ${compact ? 'grid-cols-2' : 'sm:grid-cols-2'}`}>
      <Field label="Batting Team" error={errors.batting_team}>
        <select className={cls('batting_team')} value={values.batting_team} onChange={(e) => set('batting_team', e.target.value)} disabled={disabled}>
          <option value="">Select team…</option>{teams.map((t) => <option key={t}>{t}</option>)}
        </select>
      </Field>
      <Field label="Bowling Team" error={errors.bowling_team}>
        <select className={cls('bowling_team')} value={values.bowling_team} onChange={(e) => set('bowling_team', e.target.value)} disabled={disabled}>
          <option value="">Select team…</option>{teams.map((t) => <option key={t}>{t}</option>)}
        </select>
      </Field>
      {NUM.map(([k, label, step, ph]) => (
        <Field key={k} label={label} error={errors[k]}>
          <input type="number" inputMode="decimal" step={step} className={cls(k)} value={values[k]} placeholder={ph}
                 onChange={(e) => set(k, e.target.value)} disabled={disabled} />
        </Field>
      ))}
    </div>
  )
}

export const EMPTY = { batting_team: '', bowling_team: '', overs: '', runs: '', wickets: '', runs_last_5: '', wickets_last_5: '' }
