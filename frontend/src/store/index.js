import { create } from 'zustand'
import api from '../utils/api'

export const useStore = create((set, get) => ({
  // ── Agents ──────────────────────────────────────────────────────────────
  agents: [],
  agentsLoading: false,
  fetchAgents: async () => {
    set({ agentsLoading: true })
    try {
      const { data } = await api.get('/agents')
      set({ agents: data })
    } finally {
      set({ agentsLoading: false })
    }
  },
  upsertAgent: (agent) => set(s => ({
    agents: s.agents.find(a => a.id === agent.id)
      ? s.agents.map(a => a.id === agent.id ? agent : a)
      : [agent, ...s.agents]
  })),
  removeAgent: (id) => set(s => ({ agents: s.agents.filter(a => a.id !== id) })),

  // ── Workflows ────────────────────────────────────────────────────────────
  workflows: [],
  workflowsLoading: false,
  fetchWorkflows: async () => {
    set({ workflowsLoading: true })
    try {
      const { data } = await api.get('/workflows')
      set({ workflows: data })
    } finally {
      set({ workflowsLoading: false })
    }
  },
  upsertWorkflow: (wf) => set(s => ({
    workflows: s.workflows.find(w => w.id === wf.id)
      ? s.workflows.map(w => w.id === wf.id ? wf : w)
      : [wf, ...s.workflows]
  })),

  // ── Executions ───────────────────────────────────────────────────────────
  executions: [],
  fetchExecutions: async () => {
    const { data } = await api.get('/executions?limit=50')
    set({ executions: data })
  },
  addExecution: (e) => set(s => ({ executions: [e, ...s.executions].slice(0, 100) })),
  updateExecution: (id, patch) => set(s => ({
    executions: s.executions.map(e => e.id === id ? { ...e, ...patch } : e)
  })),

  // ── Messages ─────────────────────────────────────────────────────────────
  messages: [],
  fetchMessages: async () => {
    const { data } = await api.get('/messages?limit=100')
    set({ messages: data })
  },
  addMessage: (m) => set(s => ({ messages: [...s.messages, m] })),

  // ── Live logs ────────────────────────────────────────────────────────────
  liveLogs: [],
  addLiveLog: (log) => set(s => ({ liveLogs: [...s.liveLogs.slice(-200), log] })),
  clearLogs: () => set({ liveLogs: [] }),

  // ── WS ───────────────────────────────────────────────────────────────────
  wsConnected: false,
  setWsConnected: (v) => set({ wsConnected: v }),
}))
