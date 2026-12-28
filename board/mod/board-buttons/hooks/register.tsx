import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Summary, Tab } from '../types'

const open = atom({ plugin: 'board-buttons', key: 'open' } as const, false)
const data = atom({ plugin: 'board-buttons', key: 'data' } as const, null, { shape: 'summary-2' })
const tab = atom({ plugin: 'board-buttons', key: 'tab' } as const, 'overview')

const PANE = 'tf-panel'
const ACCENT = '#7B42BC'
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

async function openPanel($: EngineInterface) {
  await $.ui.open({ id: PANE, title: 'Terraform Builder' })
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
      if (isShown) await refresh($).catch(() => {})
    })
    return next(e)
  })

  on('command.run', { command: 'tf-panel' }, async ($) => {
    await openPanel($)
    return { text: 'Terraform Builder panel opened.' }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const current = await read($, tab)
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
                <Text bold>{name}</Text>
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
            <Text bold>${total('cost').toFixed(2)} total (approximate prices)</Text>
          </Box>
        )
      return (
        <Box flexDirection="column">
          <Text bold>Project: {project || 'unknown'}</Text>
          <Text>{here ? `${fmt(here.tokens)} tokens · $${here.cost.toFixed(2)} · ${here.sessions} sessions` : 'No Terraform Builder usage in this project yet.'}</Text>
          <Text bold>All projects</Text>
          <Text>{projects.length} projects · {fmt(total('tokens'))} tokens · ${total('cost').toFixed(2)}</Text>
          <Text bold>Working now: {working.length}</Text>
          {working.map(([name]) => <Text color="#34d399">● {name}</Text>)}
        </Box>
      )
    }

    return (
      <Box flexDirection="column" gap={1}>
        <Text bold color={ACCENT}>TERRAFORM BUILDER</Text>
        <Box flexDirection="row" flexWrap="wrap" gap={1}>
          {TABS.map(([id, label]) => (
            <Button key={id} plain onPress={() => void update($, tab, () => id)}>
              <Text bold={current === id} color={current === id ? ACCENT : undefined}>{current === id ? `[${label}]` : label}</Text>
            </Button>
          ))}
          <Button key="reload" plain onPress={() => void refresh($).catch(() => $.ui.toast('board: could not read the data'))}><Text dimColor>↻ Refresh</Text></Button>
          <Button key="page" plain onPress={() => void openPage($).catch(() => $.ui.toast('board: could not open the dashboard'))}><Text color="#34d399">▣ Board</Text></Button>
        </Box>
        {body()}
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

    return (
      <Box flexDirection="column">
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
        {await next(e)}
      </Box>
    )
  })
}
