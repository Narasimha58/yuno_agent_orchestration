import { useState } from 'react'
import { Plus, MessageSquare, Edit2, Trash2, Play, Clock, Cpu, DollarSign, Bot } from 'lucide-react'
import { useStore } from '../store'
import { PageHeader, Card, Btn, Badge, StatusDot, EmptyState } from '../components/common/UI'
import AgentFormModal from '../components/agents/AgentFormModal'
import AgentChatModal from '../components/agents/AgentChatModal'
import api from '../utils/api'
import toast from 'react-hot-toast'

export default function AgentsPage() {
  const { agents, removeAgent } = useStore()
  const [showForm, setShowForm] = useState(false)
  const [editAgent, setEditAgent] = useState(null)
  const [chatAgent, setChatAgent] = useState(null)

  async function deleteAgent(a) {
    if (!confirm(`Delete "${a.name}"?`)) return
    try {
      await api.delete(`/agents/${a.id}`)
      removeAgent(a.id)
      toast.success('Agent deleted')
    } catch { toast.error('Delete failed') }
  }

  return (
    <div style={{ padding: '28px 32px', maxWidth: 1100 }}>
      <PageHeader
        title="Agents"
        subtitle={`${agents.length} configured agent${agents.length !== 1 ? 's' : ''}`}
        action={<Btn onClick={() => { setEditAgent(null); setShowForm(true) }}><Plus size={14} /> New Agent</Btn>}
      />

      {agents.length === 0 ? (
        <EmptyState
          icon={Bot}
          title="No agents yet"
          description="Create your first AI agent to get started"
          action={<Btn onClick={() => setShowForm(true)}><Plus size={14} /> Create Agent</Btn>}
        />
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 16 }}>
          {agents.map(agent => (
            <AgentCard
              key={agent.id}
              agent={agent}
              onEdit={() => { setEditAgent(agent); setShowForm(true) }}
              onDelete={() => deleteAgent(agent)}
              onChat={() => setChatAgent(agent)}
            />
          ))}
        </div>
      )}

      <AgentFormModal
        open={showForm}
        onClose={() => { setShowForm(false); setEditAgent(null) }}
        agent={editAgent}
      />

      <AgentChatModal
        open={!!chatAgent}
        onClose={() => setChatAgent(null)}
        agent={chatAgent}
      />
    </div>
  )
}

function AgentCard({ agent, onEdit, onDelete, onChat }) {
  return (
    <Card style={{ padding: 20, display: 'flex', flexDirection: 'column', gap: 14 }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{ width: 40, height: 40, borderRadius: 10, background: agent.color + '22', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 20, border: `1px solid ${agent.color}44` }}>
            {agent.avatar_emoji}
          </div>
          <div>
            <div style={{ fontWeight: 600, fontSize: 14, color: 'var(--text-primary)' }}>{agent.name}</div>
            <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>{agent.role}</div>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <StatusDot status={agent.status} />
          <Badge color={agent.is_active ? 'success' : 'muted'}>{agent.is_active ? 'Active' : 'Inactive'}</Badge>
        </div>
      </div>

      {/* Prompt preview */}
      <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.5, background: 'var(--surface-2)', borderRadius: 8, padding: '8px 10px', fontFamily: 'JetBrains Mono', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
        {agent.system_prompt}
      </div>

      {/* Tags */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
        <Badge color="brand">{agent.model.replace('llama3-', 'L3-').replace('-8192', '').replace('-32768', '')}</Badge>
        {(agent.tools || []).map(t => <Badge key={t} color="muted">{t}</Badge>)}
        {(agent.channels || []).map(c => <Badge key={c} color="warning">{c}</Badge>)}
      </div>

      {/* Stats */}
      <div style={{ display: 'flex', gap: 16, fontSize: 11, color: 'var(--text-muted)', paddingTop: 4, borderTop: '1px solid var(--border)' }}>
        <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><Play size={10} /> {agent.total_runs} runs</span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><Cpu size={10} /> {agent.total_tokens_used?.toLocaleString()} tokens</span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><DollarSign size={10} /> ${agent.total_cost_usd?.toFixed(4)}</span>
      </div>

      {/* Actions */}
      <div style={{ display: 'flex', gap: 6 }}>
        <Btn size="sm" onClick={onChat} style={{ flex: 1 }}><MessageSquare size={12} /> Chat</Btn>
        <Btn size="sm" variant="ghost" onClick={onEdit}><Edit2 size={12} /></Btn>
        <Btn size="sm" variant="danger" onClick={onDelete}><Trash2 size={12} /></Btn>
      </div>
    </Card>
  )
}
