import { useState, useRef, useEffect } from 'react'
import { Modal, Btn } from '../common/UI'
import { Send, Loader2, Paperclip, X, FileText, Image, Table, Code, File } from 'lucide-react'
import api from '../../utils/api'
import toast from 'react-hot-toast'

const FILE_ICONS = {
  pdf: FileText, docx: FileText, doc: FileText,
  xlsx: Table, xls: Table, csv: Table,
  png: Image, jpg: Image, jpeg: Image, webp: Image,
  py: Code, js: Code, ts: Code, json: Code, html: Code, css: Code,
}

function getFileIcon(filename) {
  const ext = filename.split('.').pop()?.toLowerCase()
  const Icon = FILE_ICONS[ext] || File
  return Icon
}

function getFileColor(filename) {
  const ext = filename.split('.').pop()?.toLowerCase()
  if (['pdf', 'docx', 'doc'].includes(ext)) return '#ef4444'
  if (['xlsx', 'xls', 'csv'].includes(ext)) return '#10b981'
  if (['png', 'jpg', 'jpeg', 'webp'].includes(ext)) return '#0ea5e9'
  if (['py', 'js', 'ts', 'json'].includes(ext)) return '#f59e0b'
  return 'var(--text-muted)'
}

export default function AgentChatModal({ open, onClose, agent }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [files, setFiles] = useState([])
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)
  const fileInputRef = useRef(null)

  useEffect(() => {
    if (open && agent) {
      setMessages([{
        role: 'assistant',
        content: `Hi! I'm **${agent.name}**, your ${agent.role}.\n\nHow can I help you? You can also attach files (PDF, DOCX, XLSX, CSV, images, code files) for me to analyze.`,
        ts: new Date().toISOString(),
      }])
      setInput('')
      setFiles([])
    }
  }, [open, agent?.id])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  function handleFileSelect(e) {
    const selected = Array.from(e.target.files || [])
    setFiles(f => [...f, ...selected])
    e.target.value = ''
  }

  function removeFile(idx) {
    setFiles(f => f.filter((_, i) => i !== idx))
  }

  async function send() {
    if ((!input.trim() && files.length === 0) || loading) return

    const userContent = input.trim() || (files.length > 0 ? `Please analyze the attached file(s).` : '')
    const userFiles = [...files]

    setMessages(m => [...m, {
      role: 'user',
      content: userContent,
      files: userFiles.map(f => ({ name: f.name, size: f.size })),
      ts: new Date().toISOString(),
    }])
    setInput('')
    setFiles([])
    setLoading(true)

    try {
      // Use FormData for multipart/form-data (files + text)
      const formData = new FormData()
      formData.append('message', userContent)
      formData.append('channel', 'ui')
      for (const file of userFiles) {
        formData.append('files', file)
      }

      const { data } = await api.post(`/agents/${agent.id}/run`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 120000,
      })

      setMessages(m => [...m, {
        role: 'assistant',
        content: data.response,
        ts: new Date().toISOString(),
        meta: {
          tokens: data.tokens?.total,
          cost: data.cost_usd,
          files_processed: data.files_processed,
        },
      }])
    } catch (e) {
      const errMsg = e.response?.data?.detail || 'Agent failed to respond. Check your GROQ_API_KEY and agent configuration.'
      toast.error(errMsg)
      setMessages(m => [...m, {
        role: 'error',
        content: `Error: ${errMsg}`,
        ts: new Date().toISOString(),
      }])
    } finally {
      setLoading(false)
    }
  }

  function onKey(e) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() }
  }

  if (!agent) return null

  return (
    <Modal open={open} onClose={onClose} title={`Chat with ${agent.avatar_emoji} ${agent.name}`} width={620}>
      {/* Tool badges */}
      {(agent.tools || []).length > 0 && (
        <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap', marginBottom: 12 }}>
          <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Tools:</span>
          {agent.tools.map(t => (
            <span key={t} style={{ fontSize: 10, padding: '2px 7px', borderRadius: 999, background: 'var(--brand-glow)', color: 'var(--brand-light)', fontWeight: 500 }}>
              {t}
            </span>
          ))}
        </div>
      )}

      {/* Messages */}
      <div style={{ height: 380, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 12, paddingRight: 4 }}>
        {messages.map((m, i) => (
          <div key={i} style={{ display: 'flex', justifyContent: m.role === 'user' ? 'flex-end' : 'flex-start', gap: 8 }}>
            {m.role === 'assistant' && (
              <div style={{ width: 28, height: 28, borderRadius: 8, background: agent.color + '22', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14, flexShrink: 0, marginTop: 2 }}>
                {agent.avatar_emoji}
              </div>
            )}
            <div style={{ maxWidth: '80%' }}>
              <div style={{
                padding: '10px 14px',
                borderRadius: m.role === 'user' ? '14px 14px 4px 14px' : '4px 14px 14px 14px',
                background: m.role === 'user' ? 'var(--brand)' : m.role === 'error' ? 'rgba(239,68,68,0.1)' : 'var(--surface-2)',
                color: m.role === 'user' ? '#fff' : m.role === 'error' ? 'var(--danger)' : 'var(--text-primary)',
                fontSize: 13, lineHeight: 1.6, whiteSpace: 'pre-wrap', wordBreak: 'break-word',
                border: m.role !== 'user' ? '1px solid var(--border)' : 'none',
              }}>
                {m.content}
              </div>

              {/* User's attached files */}
              {m.files?.length > 0 && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginTop: 4, justifyContent: 'flex-end' }}>
                  {m.files.map((f, fi) => {
                    const Icon = getFileIcon(f.name)
                    return (
                      <div key={fi} style={{ display: 'flex', alignItems: 'center', gap: 4, padding: '3px 8px', background: 'var(--surface-2)', borderRadius: 6, border: '1px solid var(--border)', fontSize: 11 }}>
                        <Icon size={11} style={{ color: getFileColor(f.name) }} />
                        <span style={{ color: 'var(--text-secondary)' }}>{f.name}</span>
                        <span style={{ color: 'var(--text-muted)' }}>({(f.size/1024).toFixed(1)}KB)</span>
                      </div>
                    )
                  })}
                </div>
              )}

              {/* Token/cost + files processed */}
              {m.meta && (
                <div style={{ marginTop: 4, fontSize: 10, color: 'var(--text-muted)', display: 'flex', gap: 8 }}>
                  <span>{m.meta.tokens} tokens · ${m.meta.cost?.toFixed(6)}</span>
                  {m.meta.files_processed?.length > 0 && (
                    <span style={{ color: 'var(--accent)' }}>
                      ✓ Analyzed {m.meta.files_processed.length} file(s)
                    </span>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', color: 'var(--text-muted)', fontSize: 13, paddingLeft: 36 }}>
            <Loader2 size={13} className="animate-spin" />
            <span>{agent.name} is thinking{files.length > 0 ? ' and analyzing files' : ''}...</span>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Staged files */}
      {files.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 8, padding: '8px 10px', background: 'var(--surface-2)', borderRadius: 8, border: '1px solid var(--border)' }}>
          {files.map((f, i) => {
            const Icon = getFileIcon(f.name)
            return (
              <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '4px 8px', background: 'var(--surface)', borderRadius: 6, border: '1px solid var(--border)', fontSize: 12 }}>
                <Icon size={12} style={{ color: getFileColor(f.name) }} />
                <span style={{ color: 'var(--text-primary)' }}>{f.name}</span>
                <span style={{ color: 'var(--text-muted)', fontSize: 10 }}>({(f.size/1024).toFixed(1)}KB)</span>
                <button onClick={() => removeFile(i)} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)', display: 'flex', padding: 0 }}>
                  <X size={11} />
                </button>
              </div>
            )
          })}
        </div>
      )}

      {/* Input row */}
      <div style={{ display: 'flex', gap: 6, alignItems: 'flex-end' }}>
        {/* Attach button */}
        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={loading}
          title="Attach file (PDF, DOCX, XLSX, CSV, images, code files)"
          style={{
            width: 36, height: 36, borderRadius: 8, border: '1px solid var(--border)',
            background: 'var(--surface-2)', cursor: loading ? 'not-allowed' : 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            color: files.length > 0 ? 'var(--brand)' : 'var(--text-muted)', flexShrink: 0,
            position: 'relative',
          }}
        >
          <Paperclip size={15} />
          {files.length > 0 && (
            <div style={{
              position: 'absolute', top: -6, right: -6, width: 16, height: 16,
              borderRadius: '50%', background: 'var(--brand)', color: '#fff',
              fontSize: 9, fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>{files.length}</div>
          )}
        </button>
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.txt,.md,.py,.js,.ts,.json,.html,.css,.yaml,.yml,.sql,.png,.jpg,.jpeg,.webp"
          onChange={handleFileSelect}
          style={{ display: 'none' }}
        />

        <textarea
          value={input} onChange={e => setInput(e.target.value)} onKeyDown={onKey}
          placeholder={files.length > 0 ? "Add a message about these files... (Enter to send)" : "Type a message… (Enter to send)"}
          rows={2} disabled={loading}
          style={{
            flex: 1, background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 8,
            padding: '9px 12px', fontSize: 13, color: 'var(--text-primary)', outline: 'none', resize: 'none',
            fontFamily: 'inherit', lineHeight: 1.5,
          }}
          onFocus={e => e.target.style.borderColor = 'var(--brand)'}
          onBlur={e => e.target.style.borderColor = 'var(--border)'}
        />
        <Btn onClick={send} disabled={(!input.trim() && files.length === 0) || loading} loading={loading} style={{ height: 36, flexShrink: 0 }}>
          <Send size={14} />
        </Btn>
      </div>

      <div style={{ marginTop: 6, fontSize: 10, color: 'var(--text-muted)', textAlign: 'center' }}>
        Supported: PDF, DOCX, XLSX, CSV, TXT, MD, JSON, PNG, JPG, JPEG, WEBP, Python, JS, TS, HTML, SQL
      </div>
    </Modal>
  )
}
