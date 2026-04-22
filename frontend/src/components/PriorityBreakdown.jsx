const PRIORITIES = [
  { key: 'HIGH', label: 'Alta', dot: 'high' },
  { key: 'MEDIUM', label: 'Media', dot: 'medium' },
  { key: 'LOW', label: 'Baja', dot: 'low' },
]

export default function PriorityBreakdown({ priorities }) {
  return (
    <div className="chart-card">
      <h3>Desglose de Prioridad</h3>
      <div className="priority-list">
        {PRIORITIES.map(({ key, label, dot }) => (
          <div className="priority-row" key={key}>
            <div className="priority-label">
              <span className={`priority-dot ${dot}`}></span>
              {label} ({key})
            </div>
            <div className="priority-value">{priorities[key] || 0}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
