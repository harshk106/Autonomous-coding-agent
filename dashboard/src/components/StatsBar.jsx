import React from 'react'

const colors = { done: '#22c55e', in_progress: '#3b82f6', pending: '#a3a3a3', failed: '#ef4444' }

export default function StatsBar({ stats }) {
  if (!stats || stats.total === 0) return null
  const pct = Math.round((stats.done / stats.total) * 100)

  return (
    <div style={{ marginBottom: 24 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
        <span style={{ fontWeight: 600 }}>Progress: {pct}%</span>
        <span style={{ color: '#888' }}>{stats.done}/{stats.total} tasks</span>
      </div>
      <div style={{ height: 12, background: '#1e1e2e', borderRadius: 6, overflow: 'hidden', display: 'flex' }}>
        {['done', 'in_progress', 'failed', 'pending'].map((s) =>
          stats[s] > 0 ? (
            <div key={s} style={{ width: `${(stats[s] / stats.total) * 100}%`, background: colors[s], transition: 'width 0.5s' }} />
          ) : null
        )}
      </div>
      <div style={{ display: 'flex', gap: 24, marginTop: 12 }}>
        {[['✅ Done', stats.done, colors.done], ['🔄 Active', stats.in_progress, colors.in_progress],
          ['⏳ Pending', stats.pending, colors.pending], ['❌ Failed', stats.failed, colors.failed]].map(([label, val, color]) => (
          <div key={label} style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 24, fontWeight: 700, color }}>{val}</div>
            <div style={{ fontSize: 12, color: '#888' }}>{label}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
