import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Predict from './pages/Predict'
import WhatIf from './pages/WhatIf'
import PlayerAnalytics from './pages/PlayerAnalytics'
import PlayerSearch from './pages/PlayerSearch'
import DataAnalytics from './pages/DataAnalytics'
import ModelPerformance from './pages/ModelPerformance'
import HistoryPage from './pages/HistoryPage'
import About from './pages/About'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="predict" element={<Predict />} />
        <Route path="what-if" element={<WhatIf />} />
        <Route path="players" element={<PlayerAnalytics />} />
        <Route path="player-search" element={<PlayerSearch />} />
        <Route path="analytics" element={<DataAnalytics />} />
        <Route path="models" element={<ModelPerformance />} />
        <Route path="history" element={<HistoryPage />} />
        <Route path="about" element={<About />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
