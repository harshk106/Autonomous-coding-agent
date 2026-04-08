import React, { useState } from 'react'

const statusIcon = { pending: '⏳', in_progress: '🔄', done: '✅', failed: '❌' }
const agentIcon = { coder: '💻', reviewer: '🔍', tester: '🧪', architect: '🏗️', devops: '📦' }

function TaskCard({ task }) {
  const [open, setOpen] = useState(false)
  return (
    <div onClick={() => setOpen(!open)} style={{
      background: '#1e1e2e', borderRadius: 8, padding: '12px 16px', marginBottom: 8, cursor: 'pointer',
      borderLeft: `4px solid ${task.status === 'done' ? '#22c55e' : task.status === 'failed' ? '#ef4444' : task.status === 'in_progress' ? '#3b82f6' : '#555'}`,
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span>{statusIcon[task.status] || '❓'} {task.title}</span>
        <span style={{ fontSize: 12, color: '#888' }}>{agentIcon[task.assigned_to] || '🤖'} {task.assigned_to}</span>
      </div>
      {open && (
        <div style={{ marginTop: 8, fontSize: 13, color: '#aaa' }}>
          {task.description && <p>{task.description}</p>}
          {task.result && <p><strong>Result:</strong> {task.result}</p>}
          {task.files_changed && <p><strong>Files:</strong> {task.files_changed}</p>}
          <p style={{ fontSize: 11, color: '#666' }}>
            Priority: {'⭐'.repeat(task.priority || 1)} | Type: {task.type}
            {task.started_at && ` | Started: ${task.started_at}`}
            {task.completed_at && ` | Done: ${task.completed_at}`}
          </p>
        </div>
      )}
    </div>
  )
}

export default function TaskBoard({ tasks }) {
  const [filter, setFilter] = useState('all')
  const filtered = filter === 'all' ? tasks : tasks.filter((t) => t.status === filter)

  return (
    <div>
      <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
        {['all', 'pending', 'in_progress', 'done', 'failed'].map((s) => (
          <button key={s} onClick={() => setFilter(s)} style={{
            padding: '6px 14px', borderRadius: 6, border: 'none', cursor: 'pointer',
            background: filter === s ? '#3b82f6' : '#2a2a3e', color: '#fff', fontSize: 13,
          }}>
            {s === 'all' ? 'All' : `${statusIcon[s]} ${s.replace('_', ' ')}`} ({s === 'all' ? tasks.length : tasks.filter((t) => t.status === s).length})
          </button>
        ))}
      </div>
      {filtered.length === 0 ? <p style={{ color: '#666' }}>No tasks</p> : filtered.map((t) => <TaskCard key={t.id} task={t} />)}
    </div>
  )
}
