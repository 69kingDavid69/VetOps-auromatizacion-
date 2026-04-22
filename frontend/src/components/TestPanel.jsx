import { useState } from 'react'

export default function TestPanel({ apiUrl, onAction }) {
  const [message, setMessage] = useState('')
  const [channel, setChannel] = useState('telegram')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [mode, setMode] = useState('classify') // 'classify' or 'rag'

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!message.trim()) return

    setLoading(true)
    setResult(null)

    try {
      const endpoint = mode === 'classify' ? '/classify' : '/rag'
      const payload = mode === 'classify'
        ? {
            user_id: 'test-user-dashboard',
            channel,
            message: message.trim(),
            timestamp: new Date().toISOString(),
          }
        : {
            user_id: 'test-user-dashboard',
            message: message.trim(),
            channel,
          }

      const res = await fetch(`${apiUrl}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      const data = await res.json()
      setResult(data)
      if (onAction) onAction() // Refresh metrics
    } catch (err) {
      setResult({ error: err.message })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="chart-card test-panel">
      <h3>Panel de Pruebas</h3>
      <form className="test-form" onSubmit={handleSubmit}>
        <input
          className="test-input"
          type="text"
          placeholder="Escribe un mensaje de prueba..."
          value={message}
          onChange={(e) => setMessage(e.target.value)}
        />
        <select
          className="test-select"
          value={channel}
          onChange={(e) => setChannel(e.target.value)}
        >
          <option value="telegram">Telegram</option>
          <option value="email">Email</option>
          <option value="webhook">Webhook</option>
        </select>
        <select
          className="test-select"
          value={mode}
          onChange={(e) => setMode(e.target.value)}
        >
          <option value="classify">Clasificar</option>
          <option value="rag">Consulta RAG</option>
        </select>
        <button className="test-btn" type="submit" disabled={loading}>
          {loading ? 'Procesando...' : 'Enviar'}
        </button>
      </form>
      {result && (
        <div className="test-result">
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
  )
}
