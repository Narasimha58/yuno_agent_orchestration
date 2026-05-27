import { useEffect, useRef } from 'react'
import { useStore } from '../store'

export function useWebSocket() {
  const wsRef = useRef(null)
  const reconnectRef = useRef(null)
  const { setWsConnected, addLiveLog, upsertAgent, upsertWorkflow, addExecution, updateExecution, addMessage } = useStore()

  useEffect(() => {
    function connect() {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const ws = new WebSocket(`${protocol}//${window.location.host}/ws/live`)
      wsRef.current = ws

      ws.onopen = () => {
        setWsConnected(true)
        if (reconnectRef.current) clearTimeout(reconnectRef.current)
      }

      ws.onclose = () => {
        setWsConnected(false)
        reconnectRef.current = setTimeout(connect, 3000)
      }

      ws.onerror = () => ws.close()

      ws.onmessage = (evt) => {
        try {
          const { type, data } = JSON.parse(evt.data)
          addLiveLog({ type, data, ts: new Date().toISOString() })

          switch (type) {
            case 'agent_created':
            case 'agent_updated':
              upsertAgent(data)
              break
            case 'workflow_created':
            case 'workflow_updated':
              upsertWorkflow(data)
              break
            case 'execution_started':
              addExecution({ id: data.execution_id, status: 'running', workflow_id: data.workflow_id, created_at: data.timestamp })
              break
            case 'execution_completed':
              updateExecution(data.execution_id, { status: 'completed' })
              break
            case 'node_completed':
              addMessage({
                id: Math.random().toString(36),
                sender_name: data.agent_name,
                sender_type: 'agent',
                content: data.response,
                channel: 'internal',
                created_at: data.timestamp,
                metadata: { tokens: data.tokens, cost: data.cost_usd },
              })
              break
            default:
              break
          }
        } catch (e) {
          console.warn('WS parse error', e)
        }
      }
    }

    connect()
    return () => {
      if (reconnectRef.current) clearTimeout(reconnectRef.current)
      wsRef.current?.close()
    }
  }, [])
}
