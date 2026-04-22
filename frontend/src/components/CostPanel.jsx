export default function CostPanel({ metrics }) {
  const m = metrics || {}
  return (
    <div className="chart-card">
      <h3>Resumen de Costos y Uso</h3>
      <div className="priority-list">
        <div className="priority-row">
          <div className="priority-label">
            <span className="priority-dot" style={{ background: '#3b82f6' }}></span>
            Total Mensajes Procesados
          </div>
          <div className="priority-value">{m.total_messages || 0}</div>
        </div>
        <div className="priority-row">
          <div className="priority-label">
            <span className="priority-dot" style={{ background: '#10b981' }}></span>
            Consultas RAG
          </div>
          <div className="priority-value">{m.total_rag_queries || 0}</div>
        </div>
        <div className="priority-row">
          <div className="priority-label">
            <span className="priority-dot" style={{ background: '#f59e0b' }}></span>
            Confianza Promedio
          </div>
          <div className="priority-value">{((m.avg_confidence || 0) * 100).toFixed(1)}%</div>
        </div>
        <div className="priority-row">
          <div className="priority-label">
            <span className="priority-dot" style={{ background: '#8b5cf6' }}></span>
            Costo LLM Estimado
          </div>
          <div className="priority-value">${(m.estimated_cost_usd || 0).toFixed(6)} USD</div>
        </div>
      </div>
    </div>
  )
}
