import { useState, useEffect, useCallback } from 'react'
import MetricsCards from './components/MetricsCards'
import ChannelChart from './components/ChannelChart'
import CategoryChart from './components/CategoryChart'
import PriorityBreakdown from './components/PriorityBreakdown'
import CostPanel from './components/CostPanel'
import TestPanel from './components/TestPanel'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8080'

function App() {
  const [metrics, setMetrics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [lastUpdate, setLastUpdate] = useState(null)

  const fetchMetrics = useCallback(async () => {
    try {
      const res = await fetch(`${API_URL}/metrics`)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      setMetrics(data)
      setError(null)
      setLastUpdate(new Date())
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchMetrics()
    const interval = setInterval(fetchMetrics, 5000) // Poll every 5s
    return () => clearInterval(interval)
  }, [fetchMetrics])

  return (
    <div className="dashboard">
      <header className="header">
        <div className="header-left">
          <div className="logo">🏥</div>
          <div>
            <h1>VetOps Dashboard</h1>
            <p>Centro de Operaciones Inteligente - Clinica Veterinaria PetCare</p>
          </div>
        </div>
        <div className="status-badge">
          <span className="status-dot"></span>
          {error ? `Error: ${error}` : 'Sistema activo'}
          {lastUpdate && !error && (
            <span style={{ marginLeft: 8, opacity: 0.7 }}>
              {lastUpdate.toLocaleTimeString()}
            </span>
          )}
        </div>
      </header>

      {loading && !metrics ? (
        <div className="loading">
          <div className="spinner"></div>
          Conectando con el backend...
        </div>
      ) : (
        <>
          <MetricsCards metrics={metrics} />

          <div className="charts-grid">
            <ChannelChart channels={metrics?.messages_per_channel || {}} />
            <CategoryChart distribution={metrics?.classification_distribution || {}} />
          </div>

          <div className="bottom-grid">
            <PriorityBreakdown priorities={metrics?.priority_distribution || {}} />
            <CostPanel metrics={metrics} />
          </div>

          <TestPanel apiUrl={API_URL} onAction={fetchMetrics} />
        </>
      )}
    </div>
  )
}

export default App
