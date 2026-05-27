import { useState, useEffect } from 'react'
import { Wand2, LayoutTemplate, CheckCircle } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { PageHeader, Card, Btn, Badge, Modal } from '../components/common/UI'
import { useStore } from '../store'
import api from '../utils/api'
import toast from 'react-hot-toast'

export default function TemplatesPage() {
  const [templates, setTemplates] = useState([])
  const [loading, setLoading] = useState(true)
  const [instantiating, setInstantiating] = useState(null)
  const [preview, setPreview] = useState(null)
  const { upsertWorkflow, agents, upsertAgent } = useStore()
  const navigate = useNavigate()

  useEffect(() => {
    api.get('/templates').then(({ data }) => setTemplates(data)).finally(() => setLoading(false))
  }, [])

  async function instantiate(template) {
    setInstantiating(template.id)
    try {
      const { data } = await api.post(`/templates/${template.id}/instantiate`)

      // Auto-create suggested agents and map them
      const agentIdMap = {}
      const suggestedAgents = data.suggested_agents || {}

      for (const [placeholder, agentConfig] of Object.entries(suggestedAgents)) {
        const { data: newAgent } = await api.post('/agents', agentConfig)
        upsertAgent(newAgent)
        agentIdMap[placeholder] = newAgent.id
      }

      // Replace placeholder IDs in nodes with real agent IDs
      const updatedNodes = data.workflow.nodes.map(n => ({
        ...n,
        agent_id: agentIdMap[n.agent_id] || n.agent_id,
      }))

      // Save updated workflow
      const { data: updatedWF } = await api.patch(`/workflows/${data.workflow_id}`, { nodes: updatedNodes })
      upsertWorkflow(updatedWF)

      toast.success(`"${template.name}" workflow created with ${Object.keys(suggestedAgents).length} agents!`)
      navigate(`/workflows/${data.workflow_id}`)
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to instantiate template')
    } finally {
      setInstantiating(null)
    }
  }

  const categoryColors = { content: '#6366f1', engineering: '#10b981', support: '#0ea5e9' }

  return (
    <div style={{ padding: '28px 32px', maxWidth: 900 }}>
      <PageHeader
        title="Templates"
        subtitle="Pre-built multi-agent workflows — deploy in one click"
      />

      {loading ? (
        <div style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '40px 0' }}>Loading templates...</div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {templates.map(t => (
            <Card key={t.id} style={{ padding: '22px 24px' }}>
              <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 16 }}>
                <div style={{ display: 'flex', gap: 14 }}>
                  <div style={{ fontSize: 36, lineHeight: 1 }}>{t.icon}</div>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
                      <h3 style={{ fontFamily: 'Syne, sans-serif', fontWeight: 700, fontSize: 17 }}>{t.name}</h3>
                      <Badge color="brand" style={{ background: categoryColors[t.category] + '22', color: categoryColors[t.category] }}>{t.category}</Badge>
                    </div>
                    <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: 12 }}>{t.description}</p>

                    {/* Agent flow visualization */}
                    <div style={{ display: 'flex', alignItems: 'center', gap: 4, flexWrap: 'wrap' }}>
                      {(t.nodes || []).map((node, i) => {
                        const suggested = t.suggested_agents?.[node.agent_id]
                        return (
                          <div key={node.id} style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            {i > 0 && <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>→</span>}
                            <div style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '4px 10px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 999, fontSize: 12 }}>
                              <span>{suggested?.avatar_emoji || '🤖'}</span>
                              <span style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{node.label}</span>
                              {suggested?.model && <span style={{ fontSize: 10, color: 'var(--text-muted)' }}>{suggested.model.replace('llama3-', 'L3-').replace('-8192', '')}</span>}
                            </div>
                          </div>
                        )
                      })}
                    </div>

                    {/* Tools summary */}
                    <div style={{ marginTop: 10, display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                      {Object.values(t.suggested_agents || {}).flatMap(a => a.tools || []).filter((v, i, arr) => arr.indexOf(v) === i).map(tool => (
                        <Badge key={tool} color="muted">{tool}</Badge>
                      ))}
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 6, flexShrink: 0 }}>
                  <Btn
                    onClick={() => instantiate(t)}
                    loading={instantiating === t.id}
                  >
                    <Wand2 size={13} /> Use Template
                  </Btn>
                  <Btn variant="ghost" size="sm" onClick={() => setPreview(t)}>
                    Preview
                  </Btn>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Preview modal */}
      <Modal open={!!preview} onClose={() => setPreview(null)} title={preview?.name || ''} width={620}>
        {preview && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{preview.description}</p>
            <div>
              <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 10 }}>Agents in this workflow</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {Object.entries(preview.suggested_agents || {}).map(([, agent]) => (
                  <div key={agent.name} style={{ padding: '12px 14px', background: 'var(--surface-2)', borderRadius: 10, border: '1px solid var(--border)' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
                      <span style={{ fontSize: 18 }}>{agent.avatar_emoji}</span>
                      <div>
                        <div style={{ fontWeight: 600, fontSize: 13 }}>{agent.name}</div>
                        <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{agent.role} · {agent.model}</div>
                      </div>
                      {(agent.tools || []).length > 0 && (
                        <div style={{ marginLeft: 'auto', display: 'flex', gap: 4 }}>
                          {agent.tools.map(t => <Badge key={t} color="muted">{t}</Badge>)}
                        </div>
                      )}
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'JetBrains Mono', lineHeight: 1.5 }}>
                      {agent.system_prompt.slice(0, 150)}...
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
              <Btn variant="ghost" onClick={() => setPreview(null)}>Close</Btn>
              <Btn onClick={() => { setPreview(null); instantiate(preview) }} loading={instantiating === preview.id}>
                <Wand2 size={13} /> Use Template
              </Btn>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
