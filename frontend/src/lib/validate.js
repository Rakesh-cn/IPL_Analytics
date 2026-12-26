// Client-side validation mirroring the backend rules (the backend remains the source of truth).
export const FIELDS = ['batting_team', 'bowling_team', 'overs', 'runs', 'wickets', 'runs_last_5', 'wickets_last_5']

export function validateScenario(f) {
  const e = {}
  const num = (v) => (v === '' || v === null || v === undefined ? NaN : Number(v))
  if (!f.batting_team) e.batting_team = 'Select the batting team'
  if (!f.bowling_team) e.bowling_team = 'Select the bowling team'
  if (f.batting_team && f.batting_team === f.bowling_team) e.bowling_team = 'Teams must be different'
  const overs = num(f.overs)
  if (Number.isNaN(overs)) e.overs = 'Enter overs'
  else if (overs < 5 || overs > 20) e.overs = 'Overs must be between 5 and 20'
  else {
    const balls = Math.round((overs - Math.trunc(overs)) * 10)
    if (Math.abs((overs - Math.trunc(overs)) * 10 - balls) > 1e-6 || balls > 6) e.overs = 'Use cricket notation, e.g. 12.3 (balls 0-6)'
    else if (overs >= 20 && balls) e.overs = 'Overs cannot exceed 20.0'
  }
  const int = (k, label, min, max) => {
    const v = num(f[k])
    if (Number.isNaN(v)) e[k] = `Enter ${label}`
    else if (!Number.isInteger(v)) e[k] = 'Must be a whole number'
    else if (v < min || v > max) e[k] = `Must be between ${min} and ${max}`
  }
  int('runs', 'current runs', 0, 500)
  int('wickets', 'current wickets', 0, 10)
  int('runs_last_5', 'runs in last 5 overs', 0, 300)
  int('wickets_last_5', 'wickets in last 5 overs', 0, 10)
  if (!e.runs && !e.runs_last_5 && Number(f.runs_last_5) > Number(f.runs)) e.runs_last_5 = 'Cannot exceed current runs'
  if (!e.wickets && !e.wickets_last_5 && Number(f.wickets_last_5) > Number(f.wickets)) e.wickets_last_5 = 'Cannot exceed current wickets'
  return e
}

export const toPayload = (f) => ({
  batting_team: f.batting_team, bowling_team: f.bowling_team, overs: Number(f.overs), runs: Number(f.runs),
  wickets: Number(f.wickets), runs_last_5: Number(f.runs_last_5), wickets_last_5: Number(f.wickets_last_5),
})
