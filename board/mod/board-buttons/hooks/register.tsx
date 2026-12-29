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
const GLOW = '#d68cff'
const PINK = '#ff2d78'
const CYAN = '#00e5ff'
const YELLOW = '#ffb000'
const GREEN = '#39ff14'
const WORDS = ['TERRAFORM', 'BUILDER']
const CREDIT = 'by Marcelo Gonçalves - Microsoft MVP and IBM Champion'
const LETTERS = WORDS.join('').length
// Two-row block letters, only the ones the title uses.
const FONT: Record<string, [string, string]> = {
  A: ['▄▀█', '█▀█'], B: ['█▄▄', '█▄█'], D: ['█▀▄', '█▄▀'], E: ['█▀▀', '██▄'], F: ['█▀▀', '█▀ '], I: ['█', '█'],
  L: ['█  ', '█▄▄'], M: ['█▀▄▀█', '█ ▀ █'], O: ['█▀█', '█▄█'], R: ['█▀█', '█▀▄'], T: ['▀█▀', ' █ '], U: ['█ █', '█▄█'],
}
// The widest word (37 cells) plus the frame and its padding.
const BIG_COLUMNS = 42
const NEON = [PINK, '#ff5ec4', ACCENT, '#7c83ff', CYAN]
// The entry animation: a letter per frame, then the loading bar and the boot log. At rest the atom holds the last one.
const END = 56
const FRAME_MS = 60
const frame = atom({ plugin: 'board-buttons', key: 'frame' } as const, END)
const TABS: [Tab, string][] = [['overview', 'Overview'], ['agents', 'Agents'], ['terraform', 'Terraform'], ['costs', 'Costs']]
const PHASES = ['init', 'validate', 'plan', 'apply'] as const

// Same palette and alphabetical order as the board page, so each agent keeps its color.
const COLORS = ['#7c83ff', '#34d399', '#fb923c', '#f472b6', '#2dd4bf', '#facc15', '#a78bfa', '#60a5fa', '#f87171', '#4ade80', '#38bdf8', '#e879f9', '#fbbf24', '#a3e635', '#d4a373']

const fmt = (n: number) => (n < 1e3 ? `${n}` : n < 1e6 ? `${(n / 1e3).toFixed(1)}k` : `${(n / 1e6).toFixed(1)}M`)

// The board script of the installed plugin; a copy by hand in ~/.claude/skills/board only when there is no plugin,
// so an old copy cannot hide the newer one. The cache folders are commit hashes, so their order says nothing.
async function findScript($: EngineInterface, home: string) {
  const installed = await $.fs
    .read(`${home}/.claude/plugins/installed_plugins.json`)
    .then((text) => JSON.parse(String(text)).plugins['terraform-builder@terraform-builder'][0].installPath as string)
    .catch(() => '')
  const plugin = `${installed}/skills/board/scripts/board.py`
  if (installed && (await $.fs.exists(plugin))) return plugin
  return `${home}/.claude/skills/board/scripts/board.py`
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
      await $.clock.sleep(FRAME_MS)
    }
  } finally {
    if (mine === run) await update($, frame, () => END)
  }
}

async function openPanel($: EngineInterface) {
  run++ // stop an intro still playing
  await update($, frame, () => 0)
  void refresh($).catch(() => $.ui.toast('board: could not read the data'))
  const { isPlaced } = await $.ui.open({ id: PANE, title: 'Terraform Builder' }).catch(async (err) => {
    await update($, frame, () => END)
    throw err
  })
  // Played only once the pane is on screen, so none of it runs unseen.
  if (isPlaced) void intro($).catch(() => {})
  else await update($, frame, () => END)
  // Not drawn (a narrow window, when nobody asked): leave the minimized row, which opens it by a press.
  await update($, minimized, () => !isPlaced)
}

// A .tf file in the session folder or one level down (the skill keeps one folder per environment).
async function hasTerraform($: EngineInterface, dir: string) {
  const list = (path: string) => $.fs.list(path).catch(() => [])
  const isTf = (e: { name: string }) => e.name.endsWith('.tf')
  const root = await list(dir)
  if (root.some(isTf)) return true
  for (const sub of root.filter((e) => e.kind === 'dir' && !e.name.startsWith('.') && e.name !== 'node_modules'))
    if ((await list(`${dir}/${sub.name}`)).some(isTf)) return true
  return false
}

// Outside the terminal the block letters come out broken, so the title is a drawing with real type.
// A letter not yet revealed is transparent, so the others do not move during the intro.
function titleSvg(at: number, hue: (i: number) => string) {
  const lines = WORDS.map((word, w) => {
    const before = WORDS.slice(0, w).join('').length
    const letters = [...word].map((c, i) => `<tspan fill="${hue(before + i)}"${before + i < at ? '' : ' fill-opacity="0"'}>${c}</tspan>`)
    return `<text x="0" y="${34 + w * 40}">${letters.join('')}</text>`
  })
  return `<svg xmlns="http://www.w3.org/2000/svg" width="320" height="84" viewBox="0 0 320 84" font-family="Segoe UI, Arial, sans-serif" font-size="36" font-weight="800" letter-spacing="2">${lines.join('')}</svg>`
}

// VS Code starts the session before its view connects: the panel then waits for it.
let isPending = false
function openPending($: EngineInterface) {
  if (!isPending) return
  isPending = false
  void openPanel($).catch(() => {})
}

export const register: Register = (on) => {
  // The current project, named as board.py names it: the folder of the session.
  let project = ''
  on('session.start', async ($, e, next) => {
    project = e.cwd.split(/[\\/]/).filter(Boolean).pop() ?? ''
    await update($, frame, () => END) // a reload may have cut an intro, or 0.5.0 rested lower
    await $.command.register({ name: 'tf-panel', description: 'Show the Terraform Builder panel' })
    $.clock.every(15000, async () => {
      const isShown = (await $.ui.panes()).some((p) => p.id === PANE && p.isPlaced)
      const isRunning = Object.values((await read($, data))?.agents ?? {}).some((a) => a.running)
      if (isShown || isRunning || (await read($, active)) || (await read($, minimized))) await refresh($).catch(() => {})
    })
    // Not awaited, so the session does not wait for it. A panel the person closed stays closed.
    if (!(await read($, minimized))) {
      void hasTerraform($, e.cwd)
        .then(async (found) => {
          if (!found) return
          isPending = true
          if ((await $.session.surfaces()).length) openPending($)
        })
        .catch(() => {})
    }
    return next(e)
  })

  on('session.attach', async ($, e, next) => {
    const result = await next(e)
    openPending($)
    return result
  })

  // In case no attach is raised: by the first prompt there is a view.
  on('prompt.submit', async ($, e, next) => {
    openPending($)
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
    const workers = working.reduce((s, [, a]) => s + a.running, 0)
    const isInUse = working.length > 0 || (await read($, active))
    const top = agents.filter(([, a]) => a.calls && !a.running).sort((a, b) => b[1].cost - a[1].cost).slice(0, 5)
    const colorOf = (name: string) => COLORS[agents.findIndex(([n]) => n === name) % COLORS.length]

    const phases = (p: Summary['projects'][string] | undefined) => (
      <Box flexDirection="row" flexWrap="wrap" gap={2}>
        {PHASES.map((ph) => {
          const { ok, fail } = p?.phases[ph] ?? { ok: 0, fail: 0 }
          return (
            <Text bold color={fail ? PINK : ok ? GREEN : CYAN}>
              {ph.toUpperCase()} {ok || fail ? `✔${ok} ✘${fail}` : '—'}
            </Text>
          )
        })}
      </Box>
    )

    const body = () => {
      if (!summary) return <Text color={CYAN}>loading… (↻ Refresh if it stays)</Text>
      if (current === 'agents')
        return (
          <Box flexDirection="column">
            {agents.map(([name, a], k) => (
              <Text color={COLORS[k % COLORS.length]} dimColor={!a.running && !a.calls}>
                {a.running ? '●' : '○'} {name}{a.running ? ` · ${a.running} working` : ''}  {a.calls}×{a.reads ? ` · ${a.reads} read` : ''} · {fmt(a.tokens)} tok · ${a.cost.toFixed(2)}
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
                {phases(p)}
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
          <Text bold color={YELLOW}>▌PROJECT {project || 'unknown'}</Text>
          {here ? (
            <Text bold>
              <Text color={GREEN}>${here.cost.toFixed(2)}</Text>
              <Text color={CYAN}> · {fmt(here.tokens)} tokens</Text>
              <Text color={PINK}> · {here.sessions} sessions</Text>
            </Text>
          ) : (
            <Text color={CYAN}>No Terraform Builder usage in this project yet.</Text>
          )}
          <Text bold color={YELLOW}>▌TERRAFORM CHECKS</Text>
          {phases(here)}
          <Text bold color={YELLOW}>▌AGENTS · {workers} working now · {agents.reduce((s, [, a]) => s + a.calls, 0)} calls</Text>
          {working.map(([name, a]) => <Text bold color={GREEN}>● {name} · {a.running} working · {a.calls} calls</Text>)}
          {top.map(([name, a]) => (
            <Text color={colorOf(name)}>○ {name}  {a.calls}× · {fmt(a.tokens)} tok · ${a.cost.toFixed(2)}</Text>
          ))}
          <Text bold color={YELLOW}>▌ALL PROJECTS</Text>
          <Text bold color={CYAN}>{projects.length} projects · {fmt(total('tokens'))} tokens · ${total('cost').toFixed(2)}</Text>
        </Box>
      )
    }

    const isBig = e.props.bodyColumns >= BIG_COLUMNS
    const isIntro = at < END
    // The colors run along the letters while the intro plays.
    const hue = (i: number) => NEON[(i + (isIntro ? at : 0)) % NEON.length]
    const svg = e.surface === 'terminal' ? undefined : $.ui.resolve(e)
    const title = svg ? (
      <svg.Svg source={titleSvg(at, hue)} alt="TERRAFORM BUILDER" />
    ) : isBig ? (
      <Box flexDirection="column">
        {WORDS.map((word, w) => {
          const before = WORDS.slice(0, w).join('').length
          return (
            <Box flexDirection="column">
              {[0, 1].map((row) => (
                <Text bold>
                  {[...word].map((c, i) => (
                    <Text color={hue(before + i)}>{before + i < at ? FONT[c]![row] : ' '.repeat(FONT[c]![row]!.length)} </Text>
                  ))}
                </Text>
              ))}
            </Box>
          )
        })}
      </Box>
    ) : (
      <Text bold>
        {[...WORDS.join(' ').slice(0, at)].map((c, i) => <Text color={hue(i)}>{c}</Text>)}
      </Text>
    )

    // After the letters: the bar fills, and the boot log reports one real reading at a time.
    const done = Math.max(0, Math.min(1, (at - LETTERS) / (END - LETTERS)))
    const width = Math.max(8, Math.min(24, e.props.bodyColumns - 23))
    const shown = summary ? done : Math.min(done, 0.9) // never 100% before the data is in
    const cells = Math.round(shown * width)
    const boot = [
      `project ${project || 'unknown'}`,
      summary ? `${agents.length} agents · ${workers} working` : 'reading agents…',
      summary ? PHASES.map((ph) => `${ph} ✔${here?.phases[ph].ok ?? 0} ✘${here?.phases[ph].fail ?? 0}`).join('  ') : 'reading checks…',
      summary ? `spend $${total('cost').toFixed(2)} · ${fmt(total('tokens'))} tokens` : 'reading spend…',
    ].slice(0, Math.max(0, Math.ceil((at - LETTERS) / 8)))

    return (
      <Box key="frame" flexDirection="column" gap={1} paddingX={1} borderStyle="double" borderColor={isIntro ? (at % 4 < 2 ? GLOW : ACCENT) : isInUse ? GLOW : ACCENT}>
        <Box mono flexDirection="column">
          {title}
          {!isIntro && <Text bold color={GREEN}>&gt;&gt; {TABS.find(([id]) => id === current)?.[1].toUpperCase()} :: agents · checks · spend</Text>}
          {!isIntro && <Text color={CYAN}>{CREDIT}</Text>}
        </Box>
        {isIntro ? (
          <Box mono flexDirection="column">
            <Text bold color={CYAN}>LOADING [{'▓'.repeat(cells)}{'░'.repeat(width - cells)}] {Math.round(shown * 100)}%</Text>
            {boot.map((line) => (
              <Text><Text bold color={line.endsWith('…') ? YELLOW : GREEN}>{line.endsWith('…') ? '[ .. ] ' : '[ OK ] '}</Text><Text color={CYAN}>{line}</Text></Text>
            ))}
          </Box>
        ) : (
          <Box flexDirection="column" gap={1}>
            <Box flexDirection="row" flexWrap="wrap" gap={1} borderStyle="round" borderColor={CYAN} paddingX={1}>
              {TABS.map(([id, label]) => (
                <Button key={id} plain onPress={() => void update($, tab, () => id)}>
                  <Text bold color={current === id ? '#000000' : CYAN} backgroundColor={current === id ? YELLOW : undefined}>{current === id ? `[${label}]` : label}</Text>
                </Button>
              ))}
              <Button key="reload" plain onPress={() => void refresh($).catch(() => $.ui.toast('board: could not read the data'))}><Text color={YELLOW}>↻ Refresh</Text></Button>
              <Button key="page" plain onPress={() => void openPage($).catch(() => $.ui.toast('board: could not open the dashboard'))}><Text color={GREEN}>▣ Board</Text></Button>
            </Box>
            <Box flexDirection="column" borderStyle="round" borderColor={PINK} paddingX={1}>
              {body()}
            </Box>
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
    const sum = (k: 'calls' | 'tokens' | 'cost' | 'running') => agents.reduce((s, [, a]) => s + a[k], 0)
    const isMinimized = await read($, minimized)
    const working = sum('running')
    const isInUse = working > 0 || (await read($, active))
    const spent = summary ? Object.values(summary.projects).reduce((s, p) => s + p.cost, 0) : 0

    return (
      <Box flexDirection="column">
        {/* The band has a purple frame, brighter and heavier while in use. */}
        <Box key="frame" flexDirection="column" paddingX={1} borderStyle={isInUse ? 'bold' : 'round'} borderColor={isInUse ? GLOW : ACCENT}>
          {isMinimized && (
            <Button key="restore" plain onPress={() => void openPanel($)}>
              <Text color={ACCENT}>▴ Terraform Builder panel{summary ? ` · ${working} working · $${spent.toFixed(2)}` : ''} · open</Text>
            </Button>
          )}
          <Box flexDirection="row" gap={2}>
            <Text bold color={GLOW}>◆ TERRAFORM BUILDER</Text>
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
                    {working} working now · {sum('calls')} calls · {fmt(sum('tokens'))} tokens · ${sum('cost').toFixed(2)} in total
                  </Text>
                  {agents.length === 0 && <Text dimColor>no agent called</Text>}
                  <Box flexDirection="row" flexWrap="wrap" gap={2}>
                    {agents.map(([name, a], k) => {
                      const color = COLORS[k % COLORS.length]
                      return (
                        <Box key={name} flexDirection="column" flexGrow={1} minWidth={22}>
                          <Text bold color={color}>{a.running ? '● ' : '○ '}{name}{a.running ? ` · ${a.running} working` : ''}</Text>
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
