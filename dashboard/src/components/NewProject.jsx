import React, { useState, useEffect } from 'react'
import { postApi, useApi } from '../hooks/useApi'

const steps = ['Project Info', 'Architecture & Phases', 'Select Agents', 'Agent Instructions']

const inputStyle = {
  width: '100%', padding: '10px 14px', borderRadius: 8, border: '1px solid #333',
  background: '#1e1e2e', color: '#fff', fontSize: 14, marginBottom: 12, boxSizing: 'border-box',
  fontFamily: 'inherit', resize: 'vertical',
}

export default function NewProject({ onCreated }) {
  const [step, setStep] = useState(0)
  const [name, setName] = useState('')
  const [problem, setProblem] = useState('')
  const [arch, setArch] = useState('')
  const [phases, setPhases] = useState('')
  const [selectedAgents, setSelectedAgents] = useState(['lead', 'coder', 'reviewer'])
  const [instructions, setInstructions] = useState({})
  const [loading, setLoading] = useState(false)
  const [open, setOpen] = useState(false)

  const { data: availableAgents } = useApi('/agents')

  const toggleAgent = (id) => {
    if (id === 'lead') return
    setSelectedAgents((prev) =>
      prev.includes(id) ? prev.filter((a) => a !== id) : [...prev, id]
    )
  }

  const submit = async () => {
    setLoading(true)
    const { id } = await postApi('/projects', {
      name, problem_statement: problem, architecture: arch,
      phase_plan: phases, active_agents: selectedAgents, agent_instructions: instructions,
    })
    await postApi(`/projects/${id}/start`)
    setLoading(false)
    setOpen(false)
    setStep(0)
    setName(''); setProblem(''); setArch(''); setPhases('')
    setSelectedAgents(['lead', 'coder', 'reviewer']); setInstructions({})
    onCreated?.()
  }

  if (!open) {
    return (
      <button onClick={() => setOpen(true)} style={{
        padding: '12px 24px', borderRadius: 10, border: '2px dashed #333', cursor: 'pointer',
        background: 'transparent', color: '#888', fontSize: 15, width: '100%', marginBottom: 24,
      }}>
        🚀 New Project
      </button>
    )
  }

  return (
    <div style={{ background: '#12121a', borderRadius: 12, padding: 28, marginBottom: 24, border: '1px solid #1e1e2e' }}>
      {/* Step indicator */}
      <div style={{ display: 'flex', gap: 4, marginBottom: 24 }}>
        {steps.map((s, i) => (
          <div key={s} style={{ flex: 1, textAlign: 'center' }}>
            <div style={{
              height: 4, borderRadius: 2, marginBottom: 6,
              background: i <= step ? '#3b82f6' : '#2a2a3e', transition: 'background 0.3s',
            }} />
            <span style={{ fontSize: 11, color: i === step ? '#fff' : '#555' }}>{s}</span>
          </div>
        ))}
      </div>

      {/* Step 0: Project Info */}
      {step === 0 && (
        <>
          <h3 style={{ margin: '0 0 16px', color: '#fff' }}>📝 Problem Statement</h3>
          <input placeholder="Project name" value={name} onChange={(e) => setName(e.target.value)} style={inputStyle} />
          <textarea placeholder="Describe the problem this project solves. Be specific about requirements, expected behavior, inputs/outputs..." value={problem} onChange={(e) => setProblem(e.target.value)} rows={6} style={inputStyle} />
        </>
      )}

      {/* Step 1: Architecture & Phases */}
      {step === 1 && (
        <>
          <h3 style={{ margin: '0 0 16px', color: '#fff' }}>🏗️ Architecture & Phase Plan</h3>
          <p style={{ color: '#888', fontSize: 13, marginBottom: 12 }}>Paste your architecture document or describe the tech stack, file structure, APIs, etc.</p>
          <textarea placeholder="Solution architecture (tech stack, file structure, APIs, DB schema...)" value={arch} onChange={(e) => setArch(e.target.value)} rows={6} style={inputStyle} />
          <p style={{ color: '#888', fontSize: 13, marginBottom: 12 }}>Define phases of execution. Each phase header starts a new phase.</p>
          <textarea placeholder={`Phase 1: Project Setup\nCreate folder structure, install dependencies\n\nPhase 2: Core Implementation\nBuild the main features\n\nPhase 3: Testing & Review\nWrite tests, review code`} value={phases} onChange={(e) => setPhases(e.target.value)} rows={6} style={inputStyle} />
        </>
      )}

      {/* Step 2: Select Agents */}
      {step === 2 && (
        <>
          <h3 style={{ margin: '0 0 16px', color: '#fff' }}>🤖 Select Agents</h3>
          <p style={{ color: '#888', fontSize: 13, marginBottom: 16 }}>Choose which agents will work on this project.</p>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            {(availableAgents || []).map((a) => (
              <div key={a.id} onClick={() => toggleAgent(a.id)} style={{
                padding: '14px 16px', borderRadius: 10, cursor: a.id === 'lead' ? 'default' : 'pointer',
                background: selectedAgents.includes(a.id) ? '#1a2744' : '#1e1e2e',
                border: `2px solid ${selectedAgents.includes(a.id) ? '#3b82f6' : '#2a2a3e'}`,
                opacity: a.id === 'lead' ? 0.7 : 1, transition: 'all 0.2s',
              }}>
                <div style={{ fontSize: 18, marginBottom: 4 }}>{a.icon} {a.name}</div>
                <div style={{ fontSize: 12, color: '#888' }}>{a.description}</div>
                {a.id === 'lead' && <div style={{ fontSize: 10, color: '#3b82f6', marginTop: 4 }}>Always active</div>}
              </div>
            ))}
          </div>
        </>
      )}

      {/* Step 3: Agent Instructions */}
      {step === 3 && (
        <>
          <h3 style={{ margin: '0 0 16px', color: '#fff' }}>📋 Agent Instructions</h3>
          <p style={{ color: '#888', fontSize: 13, marginBottom: 16 }}>Give specific instructions to each active agent (optional).</p>
          {selectedAgents.map((id) => {
            const agent = (availableAgents || []).find((a) => a.id === id)
            return (
              <div key={id} style={{ marginBottom: 16 }}>
                <label style={{ fontSize: 13, color: '#aaa', marginBottom: 4, display: 'block' }}>
                  {agent?.icon || '🤖'} {agent?.name || id}
                </label>
                <textarea
                  placeholder={`Instructions for ${agent?.name || id}...`}
                  value={instructions[id] || ''}
                  onChange={(e) => setInstructions({ ...instructions, [id]: e.target.value })}
                  rows={2} style={inputStyle}
                />
              </div>
            )
          })}
        </>
      )}

      {/* Navigation */}
      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 16 }}>
        <div>
          {step > 0 && (
            <button onClick={() => setStep(step - 1)} style={{
              padding: '10px 20px', borderRadius: 8, border: '1px solid #333',
              background: 'transparent', color: '#aaa', cursor: 'pointer',
            }}>← Back</button>
          )}
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button onClick={() => setOpen(false)} style={{
            padding: '10px 20px', borderRadius: 8, border: 'none',
            background: '#2a2a3e', color: '#888', cursor: 'pointer',
          }}>Cancel</button>
          {step < steps.length - 1 ? (
            <button onClick={() => setStep(step + 1)} disabled={step === 0 && (!name || !problem)} style={{
              padding: '10px 20px', borderRadius: 8, border: 'none', cursor: 'pointer',
              background: (step === 0 && (!name || !problem)) ? '#333' : '#3b82f6', color: '#fff', fontWeight: 600,
            }}>Next →</button>
          ) : (
            <button onClick={submit} disabled={loading} style={{
              padding: '10px 24px', borderRadius: 8, border: 'none', cursor: 'pointer',
              background: loading ? '#555' : '#22c55e', color: '#fff', fontWeight: 600,
            }}>{loading ? '⏳ Starting...' : '🚀 Execute'}</button>
          )}
        </div>
      </div>
    </div>
  )
}
