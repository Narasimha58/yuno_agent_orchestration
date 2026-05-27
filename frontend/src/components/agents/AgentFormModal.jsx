import { useState, useEffect } from 'react'
import { Modal, Input, Textarea, Select, Toggle, Btn } from '../common/UI'
import toast from 'react-hot-toast'
import api from '../../utils/api'
import { useStore } from '../../store'

const MODELS = [
  { value: 'llama3-8b-8192',           label: 'Llama 3 8B (Fast)' },
  { value: 'llama3-70b-8192',          label: 'Llama 3 70B (Smart)' },
  { value: 'llama-3.1-8b-instant',     label: 'Llama 3.1 8B Instant' },
  { value: 'llama-3.3-70b-versatile',  label: 'Llama 3.3 70B Versatile' },
  { value: 'mixtral-8x7b-32768',       label: 'Mixtral 8x7B' },
  { value: 'gemma-7b-it',              label: 'Gemma 7B' },
]

const TOOLS = ['calculator', 'get_current_time', 'web_search', 'http_request', 'json_formatter', 'text_summarizer']
const CHANNELS = ['telegram', 'slack', 'whatsapp']
const EMOJIS = ['🤖', '🧠', '🔬', '✍️', '💻', '🛠️', '🎯', '🔍', '🧑‍💼', '📋', '🎧', '🚀', '⚡', '🦊', '🐉']
const COLORS = ['#6366f1', '#0ea5e9', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6']

export default function AgentFormModal({ open, onClose, agent }) {
  const { upsertAgent } = useStore()
  const isEdit = !!agent

  const [form, setForm] = useState({
    name: '', role: '', system_prompt: '', model: 'llama3-8b-8192',
    tools: [], channels: [], memory_enabled: true, schedule_enabled: false,
    schedule_cron: '', schedule_task: '', temperature: 0.7,
    max_tokens_per_run: 4000, max_iterations: 10, avatar_emoji: '🤖', color: '#6366f1',
  })
  const [saving, setSaving] = useState(false)
  const [tab, setTab] = useState('basic')

  useEffect(() => {
    if (agent) setForm({ ...form, ...agent })
    else setForm({ name: '', role: '', system_prompt: '', model: 'llama3-8b-8192', tools: [], channels: [], memory_enabled: true, schedule_enabled: false, schedule_cron: '', schedule_task: '', temperature: 0.7, max_tokens_per_run: 4000, max_iterations: 10, avatar_emoji: '🤖', color: '#6366f1' })
  }, [agent, open])

  function toggleArr(key, val) {
    setForm(f => ({ ...f, [key]: f[key].includes(val) ? f[key].filter(x => x !== val) : [...f[key], val] }))
  }

  async function save() {
    if (!form.name || !form.role || !form.system_prompt) return toast.error('Name, role and system prompt are required')
    setSaving(true)
    try {
      const payload = { ...form, temperature: parseFloat(form.temperature), max_tokens_per_run: parseInt(form.max_tokens_per_run), max_iterations: parseInt(form.max_iterations) }
      const { data } = isEdit
        ? await api.patch(`/agents/${agent.id}`, payload)
        : await api.post('/agents', payload)
      upsertAgent(data)
      toast.success(isEdit ? 'Agent updated' : 'Agent created')
      onClose()
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save')
    } finally {
      setSaving(false)
    }
  }

  const TABS = [
    { id: 'basic', label: 'Basic' },
    { id: 'tools', label: 'Tools & Channels' },
    { id: 'memory', label: 'Memory' },
    { id: 'schedule', label: 'Schedule' },
    { id: 'limits', label: 'Limits' },
  ]

  return (
    <Modal open={open} onClose={onClose} title={isEdit ? `Edit — ${agent?.name}` : 'New Agent'} width={600}>
      {/* Tabs */}
      <div style={{ display: 'flex', gap: 2, marginBottom: 20, background: 'var(--surface-2)', borderRadius: 8, padding: 3 }}>
        {TABS.map(t => (
          <button key={t.id} onClick={() => setTab(t.id)} style={{
            flex: 1, padding: '6px 0', borderRadius: 6, border: 'none', cursor: 'pointer', fontSize: 12, fontWeight: 500, fontFamily: 'inherit', transition: 'all 0.15s',
            background: tab === t.id ? 'var(--brand)' : 'transparent',
            color: tab === t.id ? '#fff' : 'var(--text-muted)',
          }}>{t.label}</button>
        ))}
      </div>

      {/* Basic */}
      {tab === 'basic' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {/* Emoji + color */}
          <div style={{ display: 'flex', gap: 12, alignItems: 'flex-end' }}>
            <div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 5, fontWeight: 500 }}>Avatar</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, maxWidth: 180 }}>
                {EMOJIS.map(e => (
                  <button key={e} onClick={() => setForm(f => ({ ...f, avatar_emoji: e }))} style={{
                    width: 30, height: 30, borderRadius: 6, border: form.avatar_emoji === e ? '2px solid var(--brand)' : '1px solid var(--border)',
                    background: 'var(--surface-2)', cursor: 'pointer', fontSize: 15,
                  }}>{e}</button>
                ))}
              </div>
            </div>
            <div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 5, fontWeight: 500 }}>Color</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                {COLORS.map(c => (
                  <button key={c} onClick={() => setForm(f => ({ ...f, color: c }))} style={{
                    width: 22, height: 22, borderRadius: '50%', background: c, border: form.color === c ? '2px solid #fff' : '2px solid transparent', cursor: 'pointer',
                  }} />
                ))}
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 12 }}>
            <Input label="Name" value={form.name} onChange={v => setForm(f => ({ ...f, name: v }))} placeholder="My Agent" required style={{ flex: 1 }} />
            <Input label="Role" value={form.role} onChange={v => setForm(f => ({ ...f, role: v }))} placeholder="Research Specialist" required style={{ flex: 1 }} />
          </div>
          <Textarea label="System Prompt" value={form.system_prompt} onChange={v => setForm(f => ({ ...f, system_prompt: v }))} placeholder="You are a helpful AI assistant that..." rows={5} required />
          <Select label="Model (Groq)" value={form.model} onChange={v => setForm(f => ({ ...f, model: v }))} options={MODELS} />
        </div>
      )}

      {/* Tools & Channels */}
      {tab === 'tools' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div>
            <div style={{ fontSize: 12, color: 'var(--text-secondary)', fontWeight: 500, marginBottom: 8 }}>Tools</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {TOOLS.map(t => (
                <button key={t} onClick={() => toggleArr('tools', t)} style={{
                  padding: '5px 12px', borderRadius: 999, fontSize: 12, fontWeight: 500, cursor: 'pointer', transition: 'all 0.15s', fontFamily: 'inherit',
                  background: form.tools.includes(t) ? 'var(--brand)' : 'var(--surface-2)',
                  color: form.tools.includes(t) ? '#fff' : 'var(--text-secondary)',
                  border: form.tools.includes(t) ? '1px solid var(--brand)' : '1px solid var(--border)',
                }}>{t}</button>
              ))}
            </div>
          </div>
          <div>
            <div style={{ fontSize: 12, color: 'var(--text-secondary)', fontWeight: 500, marginBottom: 8 }}>Channels</div>
            <div style={{ display: 'flex', gap: 8 }}>
              {CHANNELS.map(ch => (
                <button key={ch} onClick={() => toggleArr('channels', ch)} style={{
                  padding: '6px 14px', borderRadius: 8, fontSize: 13, cursor: 'pointer', fontFamily: 'inherit', fontWeight: 500, transition: 'all 0.15s',
                  background: form.channels.includes(ch) ? 'var(--brand)' : 'var(--surface-2)',
                  color: form.channels.includes(ch) ? '#fff' : 'var(--text-secondary)',
                  border: form.channels.includes(ch) ? '1px solid var(--brand)' : '1px solid var(--border)',
                }}>{ch.charAt(0).toUpperCase() + ch.slice(1)}</button>
              ))}
            </div>
            {form.channels.includes('telegram') && (
              <div style={{ marginTop: 10, padding: '10px 12px', background: 'var(--surface-2)', borderRadius: 8, fontSize: 12, color: 'var(--text-secondary)' }}>
                💡 Set <code style={{ fontFamily: 'JetBrains Mono', color: 'var(--brand-light)' }}>TELEGRAM_BOT_TOKEN</code> in your <code style={{ fontFamily: 'JetBrains Mono', color: 'var(--brand-light)' }}>.env</code> to activate Telegram.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Memory */}
      {tab === 'memory' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <Toggle checked={form.memory_enabled} onChange={v => setForm(f => ({ ...f, memory_enabled: v }))} label="Enable persistent memory" />
          {form.memory_enabled && (
            <div style={{ padding: '12px', background: 'var(--surface-2)', borderRadius: 8, fontSize: 12, color: 'var(--text-secondary)' }}>
              Agent will remember conversation summaries across runs. Memory is stored per agent and injected into system prompt context.
            </div>
          )}
        </div>
      )}

      {/* Schedule */}
      {tab === 'schedule' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <Toggle checked={form.schedule_enabled} onChange={v => setForm(f => ({ ...f, schedule_enabled: v }))} label="Enable scheduled runs" />
          {form.schedule_enabled && (
            <>
              <Input label="Cron Expression" value={form.schedule_cron} onChange={v => setForm(f => ({ ...f, schedule_cron: v }))} placeholder="0 9 * * 1-5  (weekdays at 9am)" />
              <Textarea label="Scheduled Task" value={form.schedule_task} onChange={v => setForm(f => ({ ...f, schedule_task: v }))} placeholder="Generate a daily summary report..." rows={3} />
            </>
          )}
        </div>
      )}

      {/* Limits */}
      {tab === 'limits' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div style={{ display: 'flex', gap: 12 }}>
            <Input label="Max Tokens / Run" value={form.max_tokens_per_run} onChange={v => setForm(f => ({ ...f, max_tokens_per_run: v }))} type="number" style={{ flex: 1 }} />
            <Input label="Max Iterations" value={form.max_iterations} onChange={v => setForm(f => ({ ...f, max_iterations: v }))} type="number" style={{ flex: 1 }} />
          </div>
          <Input label="Temperature (0–1)" value={form.temperature} onChange={v => setForm(f => ({ ...f, temperature: v }))} type="number" style={{ width: '50%' }} />
        </div>
      )}

      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 24, paddingTop: 18, borderTop: '1px solid var(--border)' }}>
        <Btn variant="ghost" onClick={onClose}>Cancel</Btn>
        <Btn onClick={save} loading={saving}>Save Agent</Btn>
      </div>
    </Modal>
  )
}
