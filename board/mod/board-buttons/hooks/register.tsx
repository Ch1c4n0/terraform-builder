import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Summary } from '../types'

const open = atom({ plugin: 'board-buttons', key: 'open' } as const, false)
const data = atom({ plugin: 'board-buttons', key: 'data' } as const, null)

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

async function refresh($: EngineInterface) {
  const { script } = await paths($)
  const out = await $.process.run(['python', script, '--json'], { timeoutMs: 8000 })
  if (out.exitCode === 0) await update($, data, () => JSON.parse(out.stdout) as Summary)
}

export const register: Register = (on) => {
  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const isOpen = await read($, open)
    const summary = await read($, data)
    // Fire and forget: a press hook must answer within 10s.
    const board = () => void openPage($).catch(() => $.ui.toast('board: não consegui abrir o painel'))
    const details = async () => {
      await update($, open, (x) => !x)
      if (!isOpen) void refresh($).catch(() => $.ui.toast('board: não consegui ler os dados'))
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
        </Box>
        {isOpen && (
          <Box flexDirection="column" paddingLeft={2}>
            {!summary && <Text dimColor>carregando…</Text>}
            {summary && (
              <Box flexDirection="column">
                <Text bold>
                  {sum('calls')} chamadas · {fmt(sum('tokens'))} tokens · ${sum('cost').toFixed(2)} no total
                </Text>
                {agents.length === 0 && <Text dimColor>nenhum agente chamado</Text>}
                <Box flexDirection="row" flexWrap="wrap" gap={2}>
                  {agents.map(([name, a], k) => {
                    const color = COLORS[k % COLORS.length]
                    return (
                      <Box key={name} flexDirection="column" flexGrow={1} minWidth={22}>
                        <Text bold color={color}>{a.running ? '● ' : '○ '}{name}{a.running ? ' · trabalhando' : ''}</Text>
                        <Text color={a.running ? color : undefined} dimColor={!a.running}>{a.calls}×{a.reads ? ` · ${a.reads} lido` : ''} · {fmt(a.tokens)} tok · ${a.cost.toFixed(2)}</Text>
                      </Box>
                    )
                  })}
                </Box>
                <Button key="refresh" plain onPress={() => void refresh($)}><Text dimColor>↻ atualizar</Text></Button>
              </Box>
            )}
          </Box>
        )}
        {await next(e)}
      </Box>
    )
  })
}
