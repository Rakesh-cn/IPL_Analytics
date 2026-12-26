import { PageHeader } from '../components/ui'

const Section = ({ title, children }) => <section className="card p-5"><h2 className="mb-2 font-display text-xl font-bold text-ink">{title}</h2><div className="space-y-2 text-sm text-slate-600">{children}</div></section>

export default function About() {
  return (
    <>
      <PageHeader title="About the Project" subtitle="AI-Based IPL First-Innings Score Prediction and Player Analytics System — MCA major project." />
      <div className="grid gap-4 lg:grid-cols-2">
        <Section title="Objective"><p>Predict the final first-innings score of an IPL T20 match from the live match situation using regression models, and provide analytics over a separate player-profile dataset.</p></Section>
        <Section title="Machine learning"><p>Features: batting team, bowling team, runs, wickets, overs, runs in last 5 overs, wickets in last 5 overs. Target: final total. Six regressors are compared (Decision Tree, Linear, Random Forest, Lasso, SVR, MLP); Random Forest is deployed.</p><p>Based on IPL ball-by-ball data for seasons 2008–2017, so predictions reflect that era and the 8 franchises that exist throughout it.</p></Section>
        <Section title="Two independent datasets"><p>Score prediction uses only the ball-by-ball match data. The player PDF (name, DOB, batting hand, bowling skill, country) powers the player module. Player fields are <b>not</b> used as model features because the two datasets cannot be joined historically.</p></Section>
        <Section title="Honest limitations"><ul className="list-disc pl-5"><li>The prediction range is an empirical error band, not a probability.</li><li>Cricket outcomes depend on factors not in the model (pitch, toss, players, form).</li><li>Overs are in cricket notation (12.3 = 12 overs, 3 balls); valid range 5–20.</li></ul></Section>
        <Section title="Technology stack"><p>Python · FastAPI · SQLAlchemy · SQLite · scikit-learn · pandas · React · Vite · Tailwind CSS · Recharts · Axios.</p></Section>
        <Section title="Data handling"><p>Missing player values (DOB, bowling skill, country…) are stored and shown as “Unknown”. Inconsistent labels such as Right_hand / Right_Hand are normalised to “Right Hand”.</p></Section>
      </div>
    </>
  )
}
