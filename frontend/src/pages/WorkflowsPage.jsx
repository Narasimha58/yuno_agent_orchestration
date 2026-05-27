import { useState, useCallback, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ReactFlow, Background, Controls, MiniMap, addEdge, useNodesState, useEdgesState, Handle, Position } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { Plus, Play, Save, ArrowLeft, Trash2, Settings, GitBranch } from 'lucide-react'
import { useStore } from '../store'
import { PageHeader, Btn, Modal, Input, Textarea, Select, EmptyState } from '../components/common/UI'
import api from '../utils/api'
import toast from 'react-hot-toast'

// ── Custom Agent Node ─────────────────────────────────────────────────────────
function AgentNode({ data, selected }) {
  return (
    <div style={{
      background: 'var(--surface)', border: `2px solid ${selected ? 'var(--brand)' : data.color || 'var(--border)'}`,
      borderRadius: 12, padding: '12px 16px', minWidth: 180, boxShadow: selected ? `0 0 12px ${data.color || 'var(--brand)'}44` : '0 2px 8px rgba(0,0,0,0.4)',
      transition: 'all 0.15s',
    }}>
      <Handle type="target" position={Position.Left} />
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
        <span style={{ fontSize: 18 }}>{data.emoji || '🤖'}</span>
        <div>
          <div style={{ fontWeight: 600, fontSize: 13, color: 'var(--text-primary)' }}>{data.label}</div>
          <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>{data.role || 'Agent'}</div>
        </div>
      </div>
      {data.task && (
        <div style={{ fontSize: 10, color: 'var(--text-secondary)', lineHeight: 1.4, background: 'var(--surface-2)', borderRadius: 6, padding: '4px 6px', marginTop: 4, overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>
          {data.task}
        </div>
      )}
      <Handle type="source" position={Position.Right} />
    </div>
  )
}

const nodeTypes = { agentNode: AgentNode }

// ── Workflow Builder ──────────────────────────────────────────────────────────
export default function WorkflowsPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { workflows, agents, upsertWorkflow, fetchExecutions } = useStore()

  const [nodes, setNodes, onNodesChange] = useNodesState([])
  const [edges, setEdges, onEdgesChange] = useEdgesState([])
  const [workflow, setWorkflow] = useState(null)
  const [showNewWF, setShowNewWF] = useState(false)
  const [showAddNode, setShowAddNode] = useState(false)
  const [nodeTask, setNodeTask] = useState('')
  const [nodeAgent, setNodeAgent] = useState('')
  const [saving, setSaving] = useState(false)
  const [running, setRunning] = useState(false)
  const [runInput, setRunInput] = useState('')
  const [showRun, setShowRun] = useState(false)
  const [newWFName, setNewWFName] = useState('')
  const [newWFDesc, setNewWFDesc] = useState('')
  const idCounter = useRef(1)

  // Load workflow when URL changes
  useEffect(() => {
    if (id) {
      const wf = workflows.find(w => w.id === id)
      if (wf) loadWorkflow(wf)
      else {
        api.get(`/workflows/${id}`).then(({ data }) => loadWorkflow(data)).catch(() => toast.error('Workflow not found'))
      }
    }
  }, [id, workflows])

  function loadWorkflow(wf) {
    setWorkflow(wf)
    const rfNodes = (wf.nodes || []).map(n => {
      const agent = agents.find(a => a.id === n.agent_id)
      return {
        id: n.id,
        type: 'agentNode',
        position: n.position || { x: Math.random() * 400 + 50, y: 200 },
        data: {
          label: n.label || agent?.name || 'Agent',
          agent_id: n.agent_id,
          task: n.task || '',
          role: agent?.role || '',
          emoji: agent?.avatar_emoji || '🤖',
          color: agent?.color || 'var(--border)',
        },
      }
    })
    const rfEdges = (wf.edges || []).map(e => ({
      id: e.id, source: e.source, target: e.target,
      label: e.label || '', data: { condition: e.condition || '' },
      style: { stroke: 'var(--border-light)' },
    }))
    setNodes(rfNodes)
    setEdges(rfEdges)
  }

  const onConnect = useCallback(params => {
    setEdges(es => addEdge({ ...params, style: { stroke: 'var(--brand)' } }, es))
  }, [])

  async function createWorkflow() {
    if (!newWFName) return toast.error('Name required')
    try {
      const { data } = await api.post('/workflows', { name: newWFName, description: newWFDesc, nodes: [], edges: [] })
      upsertWorkflow(data)
      setShowNewWF(false)
      setNewWFName('')
      setNewWFDesc('')
      navigate(`/workflows/${data.id}`)
    } catch { toast.error('Failed to create workflow') }
  }

  function addNode() {
    if (!nodeAgent) return toast.error('Select an agent')
    const agent = agents.find(a => a.id === nodeAgent)
    const nodeId = `node_${idCounter.current++}_${Date.now()}`
    const newNode = {
      id: nodeId,
      type: 'agentNode',
      position: { x: (nodes.length * 220) + 100, y: 200 },
      data: {
        label: agent.name,
        agent_id: agent.id,
        task: nodeTask,
        role: agent.role,
        emoji: agent.avatar_emoji,
        color: agent.color,
      },
    }
    setNodes(ns => [...ns, newNode])
    setShowAddNode(false)
    setNodeTask('')
    setNodeAgent('')
    toast.success(`Added ${agent.name}`)
  }

  async function saveWorkflow() {
    if (!workflow) return
    setSaving(true)
    try {
      const dbNodes = nodes.map(n => ({
        id: n.id, agent_id: n.data.agent_id, label: n.data.label,
        task: n.data.task || '', position: n.position,
      }))
      const dbEdges = edges.map(e => ({
        id: e.id, source: e.source, target: e.target,
        label: e.label || '', condition: e.data?.condition || '',
      }))
      const { data } = await api.patch(`/workflows/${workflow.id}`, { nodes: dbNodes, edges: dbEdges })
      upsertWorkflow(data)
      toast.success('Workflow saved')
    } catch { toast.error('Save failed') } finally { setSaving(false) }
  }

  async function runWorkflow() {
    if (!runInput.trim()) return toast.error('Enter an input message')
    setRunning(true)
    setShowRun(false)
    try {
      const { data } = await api.post(`/workflows/${workflow.id}/execute`, { input: runInput })
      await fetchExecutions()
      toast.success('Workflow completed!')
      navigate('/monitor')
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Execution failed')
    } finally { setRunning(false) }
  }

  // ── List view (no workflow selected) ──────────────────────────────────────
  if (!id) {
    return (
      <div style={{ padding: '28px 32px', maxWidth: 900 }}>
        <PageHeader
          title="Workflows"
          subtitle="Build multi-agent pipelines with the visual editor"
          action={<Btn onClick={() => setShowNewWF(true)}><Plus size={14} /> New Workflow</Btn>}
        />
        {workflows.length === 0 ? (
          <EmptyState icon={GitBranch} title="No workflows yet" description="Create a workflow to connect agents into collaborative pipelines" action={<Btn onClick={() => setShowNewWF(true)}><Plus size={14} /> Create Workflow</Btn>} />
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {workflows.map(wf => (
              <div key={wf.id} onClick={() => navigate(`/workflows/${wf.id}`)} style={{
                background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 12, padding: '16px 20px',
                cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'space-between', transition: 'border-color 0.15s',
              }}
                onMouseEnter={e => e.currentTarget.style.borderColor = 'var(--border-light)'}
                onMouseLeave={e => e.currentTarget.style.borderColor = 'var(--border)'}
              >
                <div>
                  <div style={{ fontWeight: 600, fontSize: 14 }}>{wf.name}</div>
                  <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>{wf.description || 'No description'} · {wf.nodes?.length || 0} agents · {wf.total_executions} runs</div>
                </div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{new Date(wf.created_at).toLocaleDateString()}</div>
              </div>
            ))}
          </div>
        )}
        <Modal open={showNewWF} onClose={() => setShowNewWF(false)} title="New Workflow">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <Input label="Workflow Name" value={newWFName} onChange={setNewWFName} placeholder="My Pipeline" required />
            <Textarea label="Description" value={newWFDesc} onChange={setNewWFDesc} placeholder="What does this workflow do?" rows={2} />
            <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
              <Btn variant="ghost" onClick={() => setShowNewWF(false)}>Cancel</Btn>
              <Btn onClick={createWorkflow}>Create</Btn>
            </div>
          </div>
        </Modal>
      </div>
    )
  }

  // ── Builder view ──────────────────────────────────────────────────────────
  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Toolbar */}
      <div style={{ padding: '12px 20px', borderBottom: '1px solid var(--border)', background: 'var(--surface)', display: 'flex', alignItems: 'center', gap: 10 }}>
        <Btn variant="ghost" size="sm" onClick={() => navigate('/workflows')}><ArrowLeft size={13} /></Btn>
        <span style={{ fontFamily: 'Syne, sans-serif', fontWeight: 600, fontSize: 15, flex: 1 }}>{workflow?.name || 'Loading...'}</span>
        <Btn size="sm" variant="ghost" onClick={() => setShowAddNode(true)}><Plus size={13} /> Add Agent</Btn>
        <Btn size="sm" variant="ghost" onClick={saveWorkflow} loading={saving}><Save size={13} /> Save</Btn>
        <Btn size="sm" onClick={() => setShowRun(true)} loading={running}><Play size={13} /> Run</Btn>
      </div>

      {/* Canvas */}
      <div style={{ flex: 1 }}>
        <ReactFlow
          nodes={nodes} edges={edges}
          onNodesChange={onNodesChange} onEdgesChange={onEdgesChange} onConnect={onConnect}
          nodeTypes={nodeTypes} fitView
          style={{ background: 'var(--bg)' }}
        >
          <Background color="var(--border)" gap={24} size={1} />
          <Controls />
          <MiniMap nodeColor={n => n.data?.color || 'var(--brand)'} />
        </ReactFlow>
      </div>

      {/* Add Node Modal */}
      <Modal open={showAddNode} onClose={() => setShowAddNode(false)} title="Add Agent to Workflow">
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <Select label="Select Agent" value={nodeAgent} onChange={setNodeAgent} options={[
            { value: '', label: '— Choose an agent —' },
            ...agents.map(a => ({ value: a.id, label: `${a.avatar_emoji} ${a.name} (${a.role})` }))
          ]} />
          <Textarea label="Node Task (optional)" value={nodeTask} onChange={setNodeTask} placeholder="Specific instructions for this agent in the workflow..." rows={3} />
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
            <Btn variant="ghost" onClick={() => setShowAddNode(false)}>Cancel</Btn>
            <Btn onClick={addNode}>Add to Canvas</Btn>
          </div>
        </div>
      </Modal>

      {/* Run Modal */}
      <Modal open={showRun} onClose={() => setShowRun(false)} title={`Run "${workflow?.name}"`}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <Textarea label="Initial Input" value={runInput} onChange={setRunInput} placeholder="What should the workflow accomplish? E.g. 'Write a research article about quantum computing'" rows={4} required />
          <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
            This will run {nodes.length} agent{nodes.length !== 1 ? 's' : ''} in sequence. Real-time updates visible in Monitor.
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
            <Btn variant="ghost" onClick={() => setShowRun(false)}>Cancel</Btn>
            <Btn onClick={runWorkflow} loading={running}><Play size={13} /> Execute</Btn>
          </div>
        </div>
      </Modal>
    </div>
  )
}
