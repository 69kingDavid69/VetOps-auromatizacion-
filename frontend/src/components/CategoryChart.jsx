const CATEGORIES = [
  { key: 'URGENCIA', className: 'cat-urgencia' },
  { key: 'AGENDAMIENTO', className: 'cat-agendamiento' },
  { key: 'CONSULTA', className: 'cat-consulta' },
  { key: 'SEGUIMIENTO', className: 'cat-seguimiento' },
  { key: 'ADMINISTRATIVA', className: 'cat-administrativa' },
]

export default function CategoryChart({ distribution }) {
  return (
    <div className="chart-card">
      <h3>Distribucion de Clasificacion</h3>
      <div className="category-grid">
        {CATEGORIES.map(({ key, className }) => (
          <div className={`category-item ${className}`} key={key}>
            <div className="category-count">{distribution[key] || 0}</div>
            <div className="category-name">{key}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
