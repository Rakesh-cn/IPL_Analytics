// All HTTP calls to the FastAPI backend live here.
import axios from 'axios'

export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const http = axios.create({ baseURL: `${API_URL}/api`, timeout: 30000 })

/** Turn any axios failure into a human readable Error. */
function toError(err) {
  if (err.response) {
    const e = err.response.data?.error
    const out = new Error(e?.message || `Request failed (${err.response.status})`)
    out.status = err.response.status; out.code = e?.code; out.details = e?.details
    return out
  }
  if (err.code === 'ECONNABORTED') return new Error('The server took too long to respond.')
  return new Error(`Cannot reach the backend at ${API_URL}. Start it with: uvicorn backend.main:app --reload --port 8000`)
}
const call = (p) => p.then((r) => r.data).catch((e) => { throw toError(e) })

export const api = {
  health: () => call(http.get('/health')),
  teams: () => call(http.get('/teams')).then((d) => d.teams),
  predict: (body) => call(http.post('/predict', body)),
  compare: (a, b) => call(http.post('/predict/compare', { scenario_a: a, scenario_b: b })),
  players: (params) => call(http.get('/players', { params })),
  playerFilters: () => call(http.get('/players/filters')),
  playerSuggest: (q) => call(http.get('/players/search', { params: { q } })),
  player: (name) => call(http.get(`/players/${encodeURIComponent(name)}`)),
  comparePlayers: (names) => call(http.get('/players/compare', { params: { names }, paramsSerializer: { indexes: null } })),
  overview: () => call(http.get('/analytics/overview')),
  teamAnalytics: () => call(http.get('/analytics/teams')),
  modelAnalytics: () => call(http.get('/analytics/models')),
  playerAnalytics: () => call(http.get('/analytics/players')),
  history: (params) => call(http.get('/history', { params })),
  saveHistory: (body) => call(http.post('/history', body)),
  deleteHistory: (id) => call(http.delete(`/history/${id}`)),
  clearHistory: () => call(http.delete('/history')),
}
