import React from 'react'

const icon = { planner: '📋', coder: '💻', reviewer: '🔍', tester: '🧪', checker: '✅', lead: '📋' }

export function AgentLogs({ logs }) {
  return (
    <div style={{ maxHeight: 400, overflowY: 'auto' }}>
      {logs.length === 0 ? <p style={{ color: '#666' }}>No activity yet</p> : logs.map((l) => (
        <div key={l.id} style={{ padding: '6px 0', borderBottom: '1px solid #1e1e2e', fontSize: 13 }}>
          <span style={{ color: '#666' }}>{l.timestamp?.slice(11, 19)}</span>
          {' '}{icon[l.agent_role] || '🤖'} <strong>{l.agent_role}</strong> — {l.action}
          {l.message && <div style={{ color: '#888', fontSize: 12, marginTop: 2 }}>{l.message.slice(0, 150)}</div>}
        </div>
      ))}
    </div>
  )
}

export function AgentMessages({ messages }) {
  return (
    <div style={{ maxHeight: 400, overflowY: 'auto' }}>
      {messages.length === 0 ? <p style={{ color: '#666' }}>No messages yet</p> : messages.map((m) => (
        <div key={m.id} style={{ padding: '6px 0', borderBottom: '1px solid #1e1e2e', fontSize: 13 }}>
          <span style={{ color: '#666' }}>{m.timestamp?.slice(11, 19)}</span>
          {' '}{icon[m.from_agent] || '🤖'} <strong>{m.from_agent}</strong> → {icon[m.to_agent] || '🤖'} <strong>{m.to_agent}</strong>
          <div style={{ color: '#aaa', fontSize: 12, marginTop: 2 }}>{m.content.slice(0, 150)}</div>
        </div>
      ))}
    </div>
  )
}

export function LiveFeed({ events }) {
  return (
    <div style={{ maxHeight: 300, overflowY: 'auto' }}>
      {events.length === 0 ? <p style={{ color: '#666' }}>Waiting for events...</p> : events.map((e, i) => (
        <div key={i} style={{ padding: '4px 0', fontSize: 12, color: '#aaa', borderBottom: '1px solid #111' }}>
          <span style={{ color: '#3b82f6' }}>{e.event}</span> {JSON.stringify(e.data).slice(0, 120)}
        </div>
      ))}
    </div>
  )
}
