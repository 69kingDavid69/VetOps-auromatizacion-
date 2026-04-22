const CHANNEL_CONFIG = {
  telegram: { label: 'Telegram', className: 'telegram' },
  email: { label: 'Email', className: 'email' },
  webhook: { label: 'Webhook', className: 'webhook' },
}

export default function ChannelChart({ channels }) {
  const total = Object.values(channels).reduce((a, b) => a + b, 0) || 1

  // Include all known channels even if zero
  const allChannels = { telegram: 0, email: 0, webhook: 0, ...channels }

  return (
    <div className="chart-card">
      <h3>Mensajes por Canal</h3>
      <div className="channel-bars">
        {Object.entries(allChannels).map(([key, count]) => {
          const config = CHANNEL_CONFIG[key] || { label: key, className: 'webhook' }
          const pct = Math.max((count / total) * 100, count > 0 ? 8 : 2)
          return (
            <div className="channel-row" key={key}>
              <span className="channel-label">{config.label}</span>
              <div className="channel-bar-bg">
                <div
                  className={`channel-bar-fill ${config.className}`}
                  style={{ width: `${pct}%` }}
                >
                  {count}
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
