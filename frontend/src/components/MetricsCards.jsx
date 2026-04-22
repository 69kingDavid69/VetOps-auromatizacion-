export default function MetricsCards({ metrics }) {
  const m = metrics || {}
  return (
    <div className="stats-grid">
      <div className="stat-card blue">
        <div className="stat-label">Total Mensajes</div>
        <div className="stat-value">{m.total_messages || 0}</div>
        <div className="stat-sub">Procesados por el sistema</div>
      </div>
      <div className="stat-card green">
        <div className="stat-label">Consultas RAG</div>
        <div className="stat-value">{m.total_rag_queries || 0}</div>
        <div className="stat-sub">Confianza prom: {((m.avg_confidence || 0) * 100).toFixed(1)}%</div>
      </div>
      <div className="stat-card red">
        <div className="stat-label">Tasa Escalacion</div>
        <div className="stat-value">{(m.escalation_rate || 0).toFixed(1)}%</div>
        <div className="stat-sub">Mensajes de prioridad HIGH</div>
      </div>
      <div className="stat-card purple">
        <div className="stat-label">Costo Estimado</div>
        <div className="stat-value">${(m.estimated_cost_usd || 0).toFixed(4)}</div>
        <div className="stat-sub">USD (DeepSeek API)</div>
      </div>
    </div>
  )
}
