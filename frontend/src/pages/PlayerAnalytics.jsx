import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, Tooltip, XAxis, YAxis, Legend } from 'recharts'
import { CalendarDays, Globe2, HelpCircle, Users } from 'lucide-react'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { ChartCard, COLORS, ErrorBox, Loading, PageHeader, StatCard } from '../components/ui'

const Pie1 = ({ data }) => (
  <PieChart><Pie data={data} dataKey="count" nameKey="name" innerRadius={55} outerRadius={90} paddingAngle={2} label={(e) => e.name}>
    {data.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}</Pie><Tooltip /><Legend /></PieChart>
)
const Horiz = ({ data, color }) => (
  <BarChart data={data} layout="vertical" margin={{ left: 40 }}><CartesianGrid strokeDasharray="3 3" /><XAxis type="number" fontSize={11} /><YAxis type="category" dataKey="name" fontSize={11} width={140} /><Tooltip /><Bar dataKey="count" fill={color} radius={[0, 4, 4, 0]} /></BarChart>
)

export default function PlayerAnalytics() {
  const { data, loading, error, reload } = useApi(api.playerAnalytics, [])
  if (loading) return <Loading />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  const m = data.missing
  const known = data.by_country.filter((c) => c.name !== 'Unknown')
  return (
    <>
      <PageHeader title="Player Analytics" subtitle="Distributions computed from the player-profile dataset. Missing values are shown as “Unknown” and never guessed." />
      <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={Users} label="Players" value={data.total_players} />
        <StatCard icon={Globe2} label="Countries" value={known.length} tone="blue" />
        <StatCard icon={CalendarDays} label="Average age" value={data.average_age ?? '—'} hint={`${data.players_with_dob} players have a DOB`} tone="amber" />
        <StatCard icon={HelpCircle} label="Missing country / DOB" value={`${m.country} / ${m.dob}`} hint={`${m.bowling_skill} without bowling skill`} tone="red" />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="Players by country" subtitle="Country-wise player count" height={340}><Horiz data={data.by_country} color={COLORS[0]} /></ChartCard>
        <ChartCard title="Players by batting hand" height={340}><Pie1 data={data.by_batting_hand} /></ChartCard>
        <ChartCard title="Bowling skill distribution" height={380}><Horiz data={data.by_bowling_skill} color={COLORS[2]} /></ChartCard>
        <ChartCard title="Pace vs spin (derived from bowling skill text)" height={380}><Pie1 data={data.by_bowling_category} /></ChartCard>
      </div>
    </>
  )
}
