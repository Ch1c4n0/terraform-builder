export type Agent = { reads?: number; calls: number; tokens: number; cost: number; running: number }
export type Summary = { agents: Record<string, Agent>; projects: Record<string, { tokens: number; cost: number }> }

declare module 'claude-code' {
  interface PluginState {
    'board-buttons': { open: boolean; data: Summary | null }
  }
}
