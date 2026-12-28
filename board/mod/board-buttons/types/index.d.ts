export type Agent = { reads?: number; calls: number; tokens: number; cost: number; running: number }
export type Phase = { ok: number; fail: number }
export type Project = { tokens: number; cost: number; sessions: number; phases: Record<'init' | 'validate' | 'plan' | 'apply', Phase> }
export type Summary = { agents: Record<string, Agent>; projects: Record<string, Project> }
export type Tab = 'overview' | 'agents' | 'terraform' | 'costs'

declare module 'claude-code' {
  interface PluginState {
    'board-buttons': { open: boolean; data: { shape: string; value: Summary | null }; tab: Tab; minimized: boolean; active: boolean; frame: number }
  }
}
