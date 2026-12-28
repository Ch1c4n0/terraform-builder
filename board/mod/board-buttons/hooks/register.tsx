import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Summary, Tab } from '../types'

const open = atom({ plugin: 'board-buttons', key: 'open' } as const, false)
const data = atom({ plugin: 'board-buttons', key: 'data' } as const, null, { shape: 'summary-2' })
const tab = atom({ plugin: 'board-buttons', key: 'tab' } as const, 'overview')
const minimized = atom({ plugin: 'board-buttons', key: 'minimized' } as const, false)
// The terraform-builder skill is at work in the current turn.
const active = atom({ plugin: 'board-buttons', key: 'active' } as const, false)

const PANE = 'tf-panel'
const ACCENT = '#b366ff'
const DIM = '#4b2a75'
const GLOW = '#d68cff'
const PINK = '#ff2d78'
const CYAN = '#00e5ff'
const YELLOW = '#ffb000'
const GREEN = '#39ff14'
const TITLE = 'TERRAFORM BUILDER'
const NEON = [PINK, '#ff5ec4', ACCENT, '#7c83ff', CYAN]
// The entry animation: one frame per letter, then a few more for the bar. At rest the atom holds the last one.
const END = TITLE.length + 6
const frame = atom({ plugin: 'board-buttons', key: 'frame' } as const, END)
const TABS: [Tab, string][] = [['overview', 'Overview'], ['agents', 'Agents'], ['terraform', 'Terraform'], ['costs', 'Costs']]
const PHASES = ['init', 'validate', 'plan', 'apply'] as const

// Same palette and alphabetical order as the board page, so each agent keeps its color.
const COLORS = ['#7c83ff', '#34d399', '#fb923c', '#f472b6', '#2dd4bf', '#facc15', '#a78bfa', '#60a5fa', '#f87171', '#4ade80', '#38bdf8', '#e879f9', '#fbbf24', '#a3e635', '#d4a373']

const fmt = (n: number) => (n < 1e3 ? `${n}` : n < 1e6 ? `${(n / 1e3).toFixed(1)}k` : `${(n / 1e6).toFixed(1)}M`)

// The board script ships as a skill of the terraform-builder plugin, or alone in ~/.claude/skills/board.
async function findScript($: EngineInterface, home: string) {
  const own = `${home}/.claude/skills/board/scripts/board.py`
  if (await $.fs.exists(own)) return own
  const base = `${home}/.claude/plugins/cache/terraform-builder/terraform-builder`
  const versions = await $.fs.list(base).catch(() => [])
  for (const v of versions.reverse()) {
    const p = `${base}/${v.name}/skills/board/scripts/board.py`
    if (await $.fs.exists(p)) return p
  }
  return own
}

async function paths($: EngineInterface) {
  const windows = (await $.env.get('OS')) === 'Windows_NT'
  const home = (windows ? await $.env.get('USERPROFILE') : await $.env.get('HOME')) ?? ''
  return { windows, script: await findScript($, home), file: `${home}/.claude/board.html` }
}

// Standalone HTML (data embedded, no server, no Python window), opened in the browser.
async function openPage($: EngineInterface) {
  const { windows, script, file } = await paths($)
  const made = await $.process.run(['python', script, '--once', file], { timeoutMs: 8000 })
  if (made.exitCode !== 0) throw new Error(made.stderr)
  const url = `file:///${file.replace(/\\/g, '/')}`
  if (windows) await $.process.run(['cmd', '/c', 'start', '', url])
  else await $.process.run(['sh', '-c', `(xdg-open "${url}" || open "${url}") >/dev/null 2>&1`])
}

// Only what is drawn goes into state: the script's output also carries the session reports.
function trim(raw: Summary): Summary {
  return {
    agents: Object.fromEntries(Object.entries(raw.agents).map(([n, a]) => [n, { reads: a.reads, calls: a.calls, tokens: a.tokens, cost: a.cost, running: a.running }])),
    projects: Object.fromEntries(Object.entries(raw.projects).map(([n, p]) => [n, { tokens: p.tokens, cost: p.cost, sessions: p.sessions, phases: p.phases }])),
  }
}

let busy = false
async function refresh($: EngineInterface) {
  if (busy) return
  busy = true
  try {
    const { script } = await paths($)
    const out = await $.process.run(['python', script, '--json'], { timeoutMs: 8000 })
    if (out.exitCode !== 0) throw new Error(out.stderr)
    await update($, data, () => trim(JSON.parse(out.stdout) as Summary))
  } finally {
    busy = false
  }
}

let run = 0
async function intro($: EngineInterface) {
  const mine = ++run // a newer open takes over
  try {
    for (let i = 0; i <= END && mine === run; i++) {
      await update($, frame, () => i)
      await $.clock.sleep(50)
    }
  } finally {
    if (mine === run) await update($, frame, () => END)
  }
}

async function openPanel($: EngineInterface) {
  void intro($).catch(() => {})
  const { isPlaced } = await $.ui.open({ id: PANE, title: 'Terraform Builder' })
  // Not drawn (a narrow window, when nobody asked): leave the minimized row, which opens it by a press.
  await update($, minimized, () => !isPlaced)
  void refresh($).catch(() => $.ui.toast('board: could not read the data'))
}

export const register: Register = (on) => {
  // The current project, named as board.py names it: the folder of the session.
  let project = ''

  on('session.start', async ($, e, next) => {
    project = e.cwd.split(/[\\/]/).filter(Boolean).pop() ?? ''
    await $.command.register({ name: 'tf-panel', description: 'Show the Terraform Builder panel' })
    $.clock.every(15000, async () => {
      const isShown = (await $.ui.panes()).some((p) => p.id === PANE && p.isPlaced)
      const isRunning = Object.values((await read($, data))?.agents ?? {}).some((a) => a.running)
      if (isShown || isRunning || (await read($, minimized))) await refresh($).catch(() => {})
    })
    return next(e)
  })

  // The skill typed as a command or run by Claude; the board skill is only the browser page.
  on('skill.prompt', async ($, e, next) => {
    if (/^terraform-builder(:(?!board$)|$)/.test(e.skill)) {
      await update($, active, () => true)
      await openPanel($).catch(() => {})
    }
    return next(e)
  })

  // The main turn ended (a subagent's has an agentId): the border dims, unless agents still run.
  on('turn.complete', async ($, e, next) => {
    if (!e.agentId && (await read($, active))) {
      await update($, active, () => false)
      void refresh($).catch(() => {})
    }
    return next(e)
  })

  // Closed by the person, the panel stays as a row above the prompt.
  on('ui.close', async ($, e, next) => {
    const result = await next(e)
    if (e.id === PANE && e.origin.kind === 'person') await update($, minimized, () => true)
    return result
  })

  on('command.run', { command: 'tf-panel' }, async ($) => {
    await openPanel($)
    return { text: 'Terraform Builder panel opened.' }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const current = await read($, tab)
    const at = await read($, frame)
    const summary = await read($, data)
    const agents = summary ? Object.entries(summary.agents).sort((a, b) => a[0].localeCompare(b[0])) : []
    const projects = summary ? Object.entries(summary.projects).sort((a, b) => b[1].cost - a[1].cost) : []
    const total = (k: 'tokens' | 'cost') => projects.reduce((s, [, p]) => s + p[k], 0)
    const here = summary?.projects[project]
    const working = agents.filter(([, a]) => a.running)

    const body = () => {
      if (!summary) return <Text dimColor>loading…</Text>
      if (current === 'agents')
        return (
          <Box flexDirection="column">
            {agents.map(([name, a], k) => (
              <Text color={COLORS[k % COLORS.length]} dimColor={!a.running && !a.calls}>
                {a.running ? '●' : '○'} {name}{a.running ? ' · working' : ''}  {a.calls}×{a.reads ? ` · ${a.reads} read` : ''} · {fmt(a.tokens)} tok · ${a.cost.toFixed(2)}
              </Text>
            ))}
          </Box>
        )
      if (current === 'terraform')
        return (
          <Box flexDirection="column">
            {projects.map(([name, p]) => (
              <Box flexDirection="column">
                <Text bold color={CYAN}>{name}</Text>
                <Box flexDirection="row" gap={2}>
                  {PHASES.map((ph) => {
                    const { ok, fail } = p.phases[ph]
                    return (
                      <Text color={fail ? '#f87171' : ok ? '#34d399' : undefined} dimColor={!ok && !fail}>
                        {ph} {ok || fail ? `✔${ok} ✘${fail}` : '—'}
                      </Text>
                    )
                  })}
                </Box>
              </Box>
            ))}
          </Box>
        )
      if (current === 'costs')
        return (
          <Box flexDirection="column">
            {projects.map(([name, p]) => (
              <Text>${p.cost.toFixed(2)} · {fmt(p.tokens)} tok · {p.sessions} sessions · {name}</Text>
            ))}
            <Text bold color={YELLOW}>${total('cost').toFixed(2)} total (approximate prices)</Text>
          </Box>
        )
      return (
        <Box flexDirection="column">
          <Text bold color={YELLOW}>Project: {project || 'unknown'}</Text>
          <Text>{here ? `${fmt(here.tokens)} tokens · $${here.cost.toFixed(2)} · ${here.sessions} sessions` : 'No Terraform Builder usage in this project yet.'}</Text>
          <Text bold color={CYAN}>All projects</Text>
          <Text>{projects.length} projects · {fmt(total('tokens'))} tokens · ${total('cost').toFixed(2)}</Text>
          <Text bold color={GREEN}>Working now: {working.length}</Text>
          {working.map(([name]) => <Text color="#34d399">● {name}</Text>)}
        </Box>
      )
    }

    const bar = '▓▓▒▒░░'.padStart(Math.max(0, at - TITLE.length) * 6, '█')

    return (
      <Box flexDirection="column" gap={1}>
        <Box flexDirection="column">
          <Text bold>
            {[...TITLE.slice(0, at)].map((c, i) => (
              <Text color={NEON[(i + (at < END ? at : 0)) % NEON.length]}>{c}</Text>
            ))}
            {at < TITLE.length && <Text color={GREEN}>▌</Text>}
          </Text>
          {at < END && at > TITLE.length && <Text color={CYAN}>{bar}</Text>}
          {at >= END && (
            <Text>
              <Text bold color={GREEN}>&gt;&gt; </Text>
              <Text bold color={PINK}>{TABS.find(([id]) => id === current)?.[1].toUpperCase()}</Text>
              <Text color={CYAN}> :: terraform agents, checks and spend</Text>
            </Text>
          )}
        </Box>
        <Box flexDirection="row" flexWrap="wrap" gap={1} borderStyle="round" borderColor={CYAN} paddingX={1}>
          {TABS.map(([id, label]) => (
            <Button key={id} plain onPress={() => void update($, tab, () => id)}>
              <Text bold color={current === id ? '#000000' : CYAN} backgroundColor={current === id ? YELLOW : undefined}>{current === id ? `[${label}]` : label}</Text>
            </Button>
          ))}
          <Button key="reload" plain onPress={() => void refresh($).catch(() => $.ui.toast('board: could not read the data'))}><Text color={YELLOW}>↻ Refresh</Text></Button>
          <Button key="page" plain onPress={() => void openPage($).catch(() => $.ui.toast('board: could not open the dashboard'))}><Text color={GREEN}>▣ Board</Text></Button>
        </Box>
        {at >= END && (
          <Box flexDirection="column" borderStyle="round" borderColor={PINK} paddingX={1}>
            {body()}
          </Box>
        )}
      </Box>
    )
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const isOpen = await read($, open)
    const summary = await read($, data)
    // Fire and forget: a press hook must answer within 10s.
    const board = () => void openPage($).catch(() => $.ui.toast('board: could not open the dashboard'))
    const details = async () => {
      await update($, open, (x) => !x)
      if (!isOpen) void refresh($).catch(() => $.ui.toast('board: could not read the data'))
    }
    const all = summary ? Object.entries(summary.agents).sort((a, b) => a[0].localeCompare(b[0])) : []
    const agents = all
    const sum = (k: 'calls' | 'tokens' | 'cost') => agents.reduce((s, [, a]) => s + a[k], 0)
    const isMinimized = await read($, minimized)
    const working = agents.filter(([, a]) => a.running).length
    const isInUse = working > 0 || (await read($, active))
    const spent = summary ? Object.values(summary.projects).reduce((s, p) => s + p.cost, 0) : 0

    return (
      <Box flexDirection="column">
        {/* Collapsed, the band has a purple frame: dim at rest, bright while in use. */}
        <Box key="frame" flexDirection="column" paddingX={isOpen ? 0 : 1} borderStyle={isOpen ? undefined : 'round'} borderColor={isOpen ? undefined : isInUse ? GLOW : DIM}>
          {isMinimized && (
            <Button key="restore" plain onPress={() => void openPanel($)}>
              <Text color={ACCENT}>▴ Terraform Builder panel{summary ? ` · ${working} working · $${spent.toFixed(2)}` : ''} · open</Text>
            </Button>
          )}
          <Box flexDirection="row" gap={2}>
            <Text bold color="#7B42BC">Terraform Builder</Text>
            <Button key="board" plain onPress={board}><Text color="#34d399">▣ Board</Text></Button>
            <Button key="details" plain onPress={details}><Text color="#fb923c">{isOpen ? '▾' : '▸'} Details</Text></Button>
            <Button key="panel" plain onPress={() => void openPanel($)}><Text color={ACCENT}>◫ Panel</Text></Button>
          </Box>
          {isOpen && (
            <Box flexDirection="column" paddingLeft={2}>
              {!summary && <Text dimColor>loading…</Text>}
              {summary && (
                <Box flexDirection="column">
                  <Text bold>
                    {sum('calls')} calls · {fmt(sum('tokens'))} tokens · ${sum('cost').toFixed(2)} in total
                  </Text>
                  {agents.length === 0 && <Text dimColor>no agent called</Text>}
                  <Box flexDirection="row" flexWrap="wrap" gap={2}>
                    {agents.map(([name, a], k) => {
                      const color = COLORS[k % COLORS.length]
                      return (
                        <Box key={name} flexDirection="column" flexGrow={1} minWidth={22}>
                          <Text bold color={color}>{a.running ? '● ' : '○ '}{name}{a.running ? ' · working' : ''}</Text>
                          <Text color={a.running ? color : undefined} dimColor={!a.running}>{a.calls}×{a.reads ? ` · ${a.reads} read` : ''} · {fmt(a.tokens)} tok · ${a.cost.toFixed(2)}</Text>
                        </Box>
                      )
                    })}
                  </Box>
                  <Button key="refresh" plain onPress={() => void refresh($)}><Text dimColor>↻ refresh</Text></Button>
                </Box>
              )}
            </Box>
          )}
        </Box>
        {await next(e)}
      </Box>
    )
  })
}
