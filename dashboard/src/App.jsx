import React, { useState, useEffect } from 'react'
import { useApi, postApi } from './hooks/useApi'
import { useWebSocket } from './hooks/useWebSocket'
import StatsBar from './components/StatsBar'
import TaskBoard from './components/TaskBoard'
import { AgentLogs, AgentMessages, LiveFeed } from './components/ActivityFeed'
import NewProject from './components/NewProject'

const globalStyle = {
  margin: 0, padding: 0, fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  background: '#0d0d14', color: '#e0e0e0', minHeight: '100vh',
}

const agentIcons = { lead: '📋', coder: '💻', reviewer: '🔍', tester: '🧪', architect: '🏗️', checker: '✅', devops: '📦' }

function ProjectControls({ project, onRefresh }) {
  if (!project) return null
  const { running, paused } = project

  const start = async () => { await postApi(`/projects/${project.id}/start`); onRefresh() }
  const pause = async () => { await postApi(`/projects/${project.id}/pause`); onRefresh() }
  const resume = async () => { await postApi(`/projects/${project.id}/resume`); onRefresh() }

  const btnStyle = (bg) => ({
    padding: '8px 18px', borderRadius: 8, border: 'none', cursor: 'pointer',
    background: bg, color: '#fff', fontWeight: 600, fontSize: 13,
  })

  return (
    <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
      {!running && <button onClick={start} style={btnStyle('#22c55e')}>▶ Start</button>}
      {running && !paused && <button onClick={pause} style={btnStyle('#f59e0b')}>⏸ Pause</button>}
      {running && paused && <button onClick={resume} style={btnStyle('#3b82f6')}>▶ Resume</button>}
      {running && (
        <span style={{ fontSize: 12, color: paused ? '#f59e0b' : '#22c55e', fontWeight: 600 }}>
          {paused ? '⏸ Paused' : '🔄 Running'}
          {project.current_phase && ` — Phase: ${project.current_phase}`}
        </span>
      )}
      {!running && project.status !== 'setup' && (
        <span style={{ fontSize: 12, color: project.status === 'completed' ? '#22c55e' : '#f59e0b' }}>
          {project.status === 'completed' ? '✅ Completed' : `⚠️ ${project.status}`}
        </span>
      )}
    </div>
  )
}

function AgentPanel({ project }) {
  if (!project) return null
  const agents = project.active_agents || []
  const instructions = project.agent_instructions || {}

  return (
    <div style={{ background: '#12121a', borderRadius: 10, padding: 16, marginBottom: 20 }}>
      <h3 style={{ margin: '0 0 12px', fontSize: 15 }}>🤖 Active Agents</h3>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
        {agents.map((a) => (
          <div key={a} title={instructions[a] || 'No instructions'} style={{
            padding: '6px 14px', borderRadius: 20, background: '#1e1e2e', fontSize: 13,
            border: instructions[a] ? '1px solid #3b82f6' : '1px solid #2a2a3e',
          }}>
            {agentIcons[a] || '🤖'} {a}
          </div>
        ))}
      </div>
    </div>
  )
}

function ProjectInfo({ project }) {
  if (!project) return null
  return (
    <div style={{ background: '#12121a', borderRadius: 10, padding: 16, marginBottom: 20 }}>
      <div style={{ fontSize: 13, color: '#888', marginBottom: 8 }}>Problem Statement</div>
      <p style={{ margin: 0, color: '#ccc', fontSize: 14 }}>{project.problem_statement}</p>
      {project.current_phase && (
        <div style={{ marginTop: 12, padding: '8px 14px', background: '#1a2744', borderRadius: 8, fontSize: 13 }}>
          📍 Current Phase: <strong>{project.current_phase}</strong>
        </div>
      )}
    </div>
  )
}

export default function App() {
  const [selectedId, setSelectedId] = useState(null)
  const { data: projects, refresh: refreshProjects } = useApi('/projects', 5000)
  const { data: project, refresh: refreshProject } = useApi(selectedId ? `/projects/${selectedId}` : null, 3000)
  const { data: tasks, refresh: refreshTasks } = useApi(selectedId ? `/projects/${selectedId}/tasks` : null, 3000)
  const { data: logs } = useApi(selectedId ? `/projects/${selectedId}/logs` : null, 5000)
  const { data: messages } = useApi(selectedId ? `/projects/${selectedId}/messages` : null, 5000)
  const { events, connected } = useWebSocket(`ws://${window.location.hostname}:8000/ws`)

  useEffect(() => {
    if (projects?.length && !selectedId) setSelectedId(projects[0].id)
  }, [projects])

  useEffect(() => {
    if (events.length > 0) { refreshProject?.(); refreshTasks?.() }
  }, [events])

  return (
    <div style={globalStyle}>
      <div style={{ display: 'flex', minHeight: '100vh' }}>
        {/* Sidebar */}
        <div style={{ width: 280, background: '#12121a', padding: 20, borderRight: '1px solid #1e1e2e', flexShrink: 0 }}>
          <h2 style={{ margin: '0 0 4px', fontSize: 20 }}>🤖 Agent System</h2>
          <div style={{ fontSize: 11, color: connected ? '#22c55e' : '#ef4444', marginBottom: 24 }}>
            {connected ? '● Live' : '○ Disconnected'}
          </div>

          <h4 style={{ color: '#555', fontSize: 11, textTransform: 'uppercase', marginBottom: 8 }}>Projects</h4>
          {projects?.map((p) => (
            <div key={p.id} onClick={() => setSelectedId(p.id)} style={{
              padding: '10px 12px', borderRadius: 8, marginBottom: 4, cursor: 'pointer',
              background: selectedId === p.id ? '#1e1e3a' : 'transparent',
              borderLeft: selectedId === p.id ? '3px solid #3b82f6' : '3px solid transparent',
            }}>
              <div style={{ fontWeight: 500, fontSize: 14 }}>{p.name}</div>
              <div style={{ fontSize: 11, color: '#555', display: 'flex', gap: 8, marginTop: 2 }}>
                <span style={{ color: p.running ? '#22c55e' : p.status === 'completed' ? '#22c55e' : '#888' }}>
                  {p.running ? '● running' : p.status}
                </span>
                {p.stats && <span>{p.stats.done}/{p.stats.total}</span>}
              </div>
            </div>
          ))}
        </div>

        {/* Main */}
        <div style={{ flex: 1, padding: 32, maxWidth: 1200, overflowY: 'auto' }}>
          <NewProject onCreated={refreshProjects} />

          {project ? (
            <>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
                <h1 style={{ margin: 0, fontSize: 26 }}>{project.name}</h1>
                <ProjectControls project={project} onRefresh={refreshProject} />
              </div>

              <ProjectInfo project={project} />
              <AgentPanel project={project} />
              <StatsBar stats={project.stats} />

              <h2 style={{ fontSize: 17, marginBottom: 12 }}>📋 Tasks</h2>
              <TaskBoard tasks={tasks || []} />

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24, marginTop: 32 }}>
                <div>
                  <h3 style={{ fontSize: 15 }}>📜 Agent Activity</h3>
                  <AgentLogs logs={logs || []} />
                </div>
                <div>
                  <h3 style={{ fontSize: 15 }}>💬 Agent Messages</h3>
                  <AgentMessages messages={messages || []} />
                </div>
              </div>

              <div style={{ marginTop: 32 }}>
                <h3 style={{ fontSize: 15 }}>⚡ Live Events</h3>
                <LiveFeed events={events} />
              </div>
            </>
          ) : (
            <div style={{ textAlign: 'center', padding: 60, color: '#555' }}>
              <div style={{ fontSize: 48, marginBottom: 16 }}>🤖</div>
              <p>Create a project to get started</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
