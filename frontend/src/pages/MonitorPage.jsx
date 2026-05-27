import { useState, useEffect, useRef } from 'react'
import { Activity, RefreshCw, Cpu, DollarSign, CheckCircle, XCircle, Clock, Zap } from 'lucide-react'
import { useStore } from '../store'
import { PageHeader, Card, Badge, StatusDot, Btn } from '../components/common/UI'
import api from '../utils/api'
import { formatDistanceToNow } from 'date-fns'

export default function MonitorPage() {
  const { executions, liveLogs, clearLogs, fetchExecutions } = useStore()
  const [selectedExec, setSelectedExec] = useState(null)
  const [execMessages, setExecMessages] = useState([])
  const [refreshing, setRefreshing] = useState(false)
  const logsEndRef = useRef(null)

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [liveLogs])

  async function refresh() {
    setRefreshing(true)
    await fetchExecutions()
    setRefreshing(false)
  }

  async function loadExecMessages(execId) {
    try {
      const { data } = await api.get(`/messages/execution/${execId}`)
      setExecMessages(data)
    } catch { setExecMessages([]) }
  }

  function selectExec(e) {
    setSelectedExec(e)
    loadExecMessages(e.id)
  }

  // Aggregate stats
  const totalTokens = executions.reduce((s, e) => s + (e.total_tokens || 0), 0)
  const totalCost = executions.reduce((s, e) => s + (e.estimated_cost_usd || 0), 0)
  const completed = executions.filter(e => e.status === 'completed').length
  const failed = executions.filter(e => e.status === 'failed').length

  return (
    <div style={{ padding: '28px 32px', height: '100%', display: 'flex', flexDirection: 'column', gap: 20 }}>
      <PageHeader
        title="Monitor"
        subtitle="Live executions, logs & cost tracking"
        action={<Btn variant="ghost" size="sm" onClick={refresh} loading={refreshing}><RefreshCw size={13} /> Refresh</Btn>}
      />

      {/* Stats */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12 }}>
        {[
          { icon: Activity, label: 'Total Runs', value: executions.length, color: 'var(--brand)' },
          { icon: CheckCircle, label: 'Completed', value: completed, color: 'var(--accent)' },
          { icon: Cpu, label: 'Total Tokens', value: totalTokens.toLocaleString(), color: '#0ea5e9' },
          { icon: DollarSign, label: 'Est. Cost', value: `$${totalCost.toFixed(4)}`, color: '#f59e0b' },
        ].map(({ icon: Icon, label, value, color }) => (
          <Card key={label} style={{ padding: '16px 18px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
              <Icon size={14} style={{ color }} />
              <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 500, textTransform: 'uppercase', letterSpacing: '0.05em' }}>{label}</span>
            </div>
            <div style={{ fontSize: 22, fontFamily: 'Syne, sans-serif', fontWeight: 700, color: 'var(--text-primary)' }}>{value}</div>
          </Card>
        ))}
      </div>

      <div style={{ display: 'flex', gap: 16, flex: 1, minHeight: 0 }}>
        {/* Executions list */}
        <div style={{ width: 320, display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
          <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 4 }}>Recent Executions</div>
          {executions.length === 0 && (
            <div style={{ fontSize: 13, color: 'var(--text-muted)', textAlign: 'center', padding: '30px 0' }}>No executions yet</div>
          )}
          {executions.map(e => (
            <div
              key={e.id}
              onClick={() => selectExec(e)}
              style={{
                background: selectedExec?.id === e.id ? 'var(--surface-2)' : 'var(--surface)',
                border: `1px solid ${selectedExec?.id === e.id ? 'var(--brand)' : 'var(--border)'}`,
                borderRadius: 10, padding: '12px 14px', cursor: 'pointer', transition: 'all 0.15s',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <StatusDot status={e.status} />
                  <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-primary)' }}>
                    {e.workflow_name || 'Agent Run'}
                  </span>
                </div>
                <StatusBadge status={e.status} />
              </div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                {e.trigger_source} · {e.total_tokens?.toLocaleString() || 0} tokens · ${e.estimated_cost_usd?.toFixed(5) || '0'}
              </div>
              <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 3 }}>
                {e.created_at ? formatDistanceToNow(new Date(e.created_at), { addSuffix: true }) : ''}
              </div>
            </div>
          ))}
        </div>

        {/* Detail pane */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 12, minWidth: 0 }}>
          {selectedExec ? (
            <>
              {/* Execution detail */}
              <Card style={{ padding: '14px 18px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
                  <StatusDot status={selectedExec.status} />
                  <span style={{ fontWeight: 600 }}>{selectedExec.workflow_name || 'Agent Run'}</span>
                  <StatusBadge status={selectedExec.status} />
                  <span style={{ fontSize: 11, color: 'var(--text-muted)', marginLeft: 'auto' }}>
                    {selectedExec.total_tokens?.toLocaleString()} tokens · ${selectedExec.estimated_cost_usd?.toFixed(5)}
                  </span>
                </div>
                {selectedExec.input_data?.message && (
                  <div style={{ fontSize: 12, color: 'var(--text-muted)', fontFamily: 'JetBrains Mono', background: 'var(--surface-2)', padding: '6px 10px', borderRadius: 6 }}>
                    Input: {selectedExec.input_data.message || selectedExec.input_data.input}
                  </div>
                )}
                {selectedExec.output_data?.response && (
                  <div style={{ fontSize: 12, color: 'var(--text-primary)', background: 'var(--surface-2)', padding: '8px 10px', borderRadius: 6, marginTop: 6, lineHeight: 1.5, whiteSpace: 'pre-wrap', maxHeight: 120, overflowY: 'auto' }}>
                    {selectedExec.output_data.response || selectedExec.output_data.final_output}
                  </div>
                )}
              </Card>

              {/* Inter-agent messages */}
              {execMessages.length > 0 && (
                <Card style={{ padding: '14px 18px', flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 0 }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 10 }}>Agent Messages</div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {execMessages.map(m => (
                      <div key={m.id} style={{ display: 'flex', gap: 10, padding: '8px', borderRadius: 8, background: 'var(--surface-2)' }}>
                        <div style={{ width: 6, borderRadius: 3, background: m.sender_type === 'user' ? 'var(--brand)' : m.sender_type === 'system' ? 'var(--text-muted)' : 'var(--accent)', flexShrink: 0 }} />
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <div style={{ display: 'flex', gap: 6, marginBottom: 4 }}>
                            <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-primary)' }}>{m.sender_name}</span>
                            {m.recipient_name && <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>→ {m.recipient_name}</span>}
                            <span style={{ fontSize: 10, color: 'var(--text-muted)', marginLeft: 'auto' }}>{new Date(m.created_at).toLocaleTimeString()}</span>
                          </div>
                          <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.5, whiteSpace: 'pre-wrap', wordBreak: 'break-word', maxHeight: 100, overflowY: 'auto' }}>
                            {m.content}
                          </div>
                          {m.metadata?.tokens && (
                            <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 3 }}>
                              {m.metadata.tokens.total} tokens · ${m.metadata.cost?.toFixed(6)}
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              )}
            </>
          ) : (
            // Live log stream
            <Card style={{ flex: 1, padding: '14px 18px', display: 'flex', flexDirection: 'column' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <Zap size={13} style={{ color: 'var(--brand)' }} />
                  <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Live Event Stream</span>
                </div>
                <Btn variant="ghost" size="sm" onClick={clearLogs}>Clear</Btn>
              </div>
              <div style={{ flex: 1, overflowY: 'auto', fontFamily: 'JetBrains Mono', fontSize: 11, lineHeight: 1.8 }}>
                {liveLogs.length === 0 && (
                  <div style={{ color: 'var(--text-muted)', textAlign: 'center', paddingTop: 40 }}>Waiting for events...</div>
                )}
                {liveLogs.map((log, i) => (
                  <div key={i} style={{ display: 'flex', gap: 10, padding: '1px 0', color: getLogColor(log.type) }}>
                    <span style={{ color: 'var(--text-muted)', flexShrink: 0 }}>{new Date(log.ts).toLocaleTimeString()}</span>
                    <span style={{ color: 'var(--brand-light)', flexShrink: 0 }}>[{log.type}]</span>
                    <span style={{ color: 'var(--text-secondary)', wordBreak: 'break-all' }}>
                      {log.data?.agent_name && `${log.data.agent_name}: `}
                      {log.data?.response?.slice(0, 120) || log.data?.message?.slice(0, 120) || JSON.stringify(log.data).slice(0, 120)}
                    </span>
                  </div>
                ))}
                <div ref={logsEndRef} />
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}

function StatusBadge({ status }) {
  const map = { completed: 'success', failed: 'danger', running: 'brand', pending: 'muted' }
  return <Badge color={map[status] || 'muted'}>{status}</Badge>
}

function getLogColor(type) {
  if (type?.includes('error') || type?.includes('fail')) return 'var(--danger)'
  if (type?.includes('complete')) return 'var(--accent)'
  return 'var(--text-secondary)'
}
