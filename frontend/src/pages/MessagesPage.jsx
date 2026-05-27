import { useState } from 'react'
import { MessageSquare, RefreshCw } from 'lucide-react'
import { useStore } from '../store'
import { PageHeader, Card, Badge, Btn, EmptyState } from '../components/common/UI'
import { formatDistanceToNow } from 'date-fns'

const CHANNEL_COLORS = { telegram: '#0088cc', slack: '#4a154b', internal: 'var(--border)', ui: 'var(--brand)' }
const CHANNEL_ICONS = { telegram: '✈️', slack: '💬', internal: '🔗', ui: '🌐', whatsapp: '📱' }

export default function MessagesPage() {
  const { messages, fetchMessages } = useStore()
  const [filter, setFilter] = useState('all')
  const [refreshing, setRefreshing] = useState(false)

  const channels = ['all', ...new Set(messages.map(m => m.channel))]
  const filtered = filter === 'all' ? messages : messages.filter(m => m.channel === filter)

  async function refresh() {
    setRefreshing(true)
    await fetchMessages()
    setRefreshing(false)
  }

  return (
    <div style={{ padding: '28px 32px', maxWidth: 900 }}>
      <PageHeader
        title="Messages"
        subtitle="All agent and channel conversations"
        action={<Btn variant="ghost" size="sm" onClick={refresh} loading={refreshing}><RefreshCw size={13} /> Refresh</Btn>}
      />

      {/* Channel filter */}
      <div style={{ display: 'flex', gap: 6, marginBottom: 20, flexWrap: 'wrap' }}>
        {channels.map(ch => (
          <button key={ch} onClick={() => setFilter(ch)} style={{
            padding: '5px 14px', borderRadius: 999, fontSize: 12, fontWeight: 500, cursor: 'pointer', fontFamily: 'inherit', transition: 'all 0.15s',
            background: filter === ch ? 'var(--brand)' : 'var(--surface)',
            color: filter === ch ? '#fff' : 'var(--text-secondary)',
            border: filter === ch ? '1px solid var(--brand)' : '1px solid var(--border)',
          }}>
            {CHANNEL_ICONS[ch] || '💬'} {ch === 'all' ? 'All' : ch.charAt(0).toUpperCase() + ch.slice(1)}
            {ch !== 'all' && <span style={{ marginLeft: 5, fontSize: 10, opacity: 0.7 }}>({messages.filter(m => m.channel === ch).length})</span>}
          </button>
        ))}
      </div>

      {filtered.length === 0 ? (
        <EmptyState icon={MessageSquare} title="No messages yet" description="Messages appear here once agents start running" />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {filtered.map(msg => (
            <MessageRow key={msg.id} msg={msg} />
          ))}
        </div>
      )}
    </div>
  )
}

function MessageRow({ msg }) {
  const [expanded, setExpanded] = useState(false)
  const isLong = msg.content?.length > 200

  return (
    <Card style={{ padding: '12px 16px' }} onClick={isLong ? () => setExpanded(e => !e) : undefined}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
        {/* Channel indicator */}
        <span style={{ fontSize: 13 }}>{CHANNEL_ICONS[msg.channel] || '💬'}</span>
        <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>{msg.channel}</span>
        <div style={{ height: 12, width: 1, background: 'var(--border)' }} />

        {/* Sender */}
        <span style={{ fontSize: 12, fontWeight: 600, color: msg.sender_type === 'user' ? 'var(--brand-light)' : msg.sender_type === 'system' ? 'var(--text-muted)' : 'var(--accent)' }}>
          {msg.sender_name || msg.sender_id}
        </span>
        {msg.recipient_name && (
          <>
            <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>→</span>
            <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{msg.recipient_name}</span>
          </>
        )}

        <span style={{ marginLeft: 'auto', fontSize: 10, color: 'var(--text-muted)' }}>
          {msg.created_at ? formatDistanceToNow(new Date(msg.created_at), { addSuffix: true }) : ''}
        </span>

        <Badge color={msg.sender_type === 'user' ? 'brand' : msg.sender_type === 'system' ? 'muted' : 'success'}>
          {msg.sender_type}
        </Badge>
      </div>

      {/* Content */}
      <div style={{
        fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6, whiteSpace: 'pre-wrap', wordBreak: 'break-word',
        maxHeight: expanded ? 'none' : 80, overflow: expanded ? 'visible' : 'hidden',
        background: 'var(--surface-2)', padding: '8px 10px', borderRadius: 8,
        fontFamily: msg.message_type === 'tool_call' ? 'JetBrains Mono' : 'inherit',
        fontSize: msg.message_type === 'tool_call' ? 11 : 13,
      }}>
        {msg.content}
      </div>
      {isLong && (
        <div style={{ fontSize: 11, color: 'var(--brand-light)', marginTop: 4, cursor: 'pointer' }}>
          {expanded ? '▲ Show less' : '▼ Show more'}
        </div>
      )}
      {msg.metadata?.tokens && (
        <div style={{ marginTop: 6, fontSize: 10, color: 'var(--text-muted)' }}>
          {msg.metadata.tokens.total} tokens · ${msg.metadata.cost?.toFixed(6)}
        </div>
      )}
    </Card>
  )
}
