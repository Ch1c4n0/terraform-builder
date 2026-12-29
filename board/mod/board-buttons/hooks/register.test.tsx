import { expect, test } from 'claude-code/testing'

const PANE = {
  plugin: 'board-buttons',
  component: 'Pane',
  requestId: 'tf-panel',
  props: { title: 'Terraform Builder', isFocused: false, bodyColumns: 60, placement: 'dock', scroll: { offset: 0, bodyRows: 30 }, view: {} },
} as const

const zero = { ok: 0, fail: 0 }
const SUMMARY = {
  agents: { aws: { calls: 2, tokens: 1500, cost: 0.5, running: 1 } },
  projects: { demo: { tokens: 2000, cost: 1.25, sessions: 1, phases: { init: zero, validate: { ok: 3, fail: 1 }, plan: zero, apply: zero } } },
}

test('the panel says it is loading before there is data', async ($) => {
  const ui = await $.ui.mount({ ...PANE, surface: 'vscode' })
  expect((await ui.find({ type: 'Text', text: /loading/ }))?.text).toContain('loading…')
  await ui.unmount()
})

test('each tab shows its data', async ($, on) => {
  on('state.get', (_, e, next) => (e.key === 'data' ? { value: { value: { shape: 'summary-2', value: SUMMARY }, version: 1 } } : next(e)))
  for (const surface of ['terminal', 'vscode'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    for (const [id, text] of [['agents', /aws · 1 working/], ['terraform', /VALIDATE ✔3 ✘1/], ['costs', /total/], ['overview', /1 working now/]] as const) {
      await ui.press({ key: id })
      expect(await ui.find({ type: 'Text', text })).toBeDefined()
    }
    await ui.unmount()
  }
})

test('two runs of one agent count as two', async ($, on) => {
  const two = { ...SUMMARY, agents: { azure: { calls: 5, tokens: 1, cost: 0, running: 2 } } }
  on('state.get', (_, e, next) => (e.key === 'data' ? { value: { value: { shape: 'summary-2', value: two }, version: 1 } } : next(e)))
  const ui = await $.ui.mount({ ...PANE, surface: 'vscode' })
  for (const [id, text] of [['overview', /2 working now · 5 calls/], ['overview', /azure · 2 working · 5 calls/], ['agents', /azure · 2 working/]] as const) {
    await ui.press({ key: id })
    expect(await ui.find({ type: 'Text', text })).toBeDefined()
  }
  await ui.unmount()
})

test('the skill opens the panel; where it cannot be drawn, the minimized row stays', async ($, on) => {
  const opened: string[] = []
  let isPlaced = true
  on('ui.open', (_, e) => {
    opened.push(e.id)
    return { value: isPlaced ? { isPlaced } : { isPlaced, reason: 'narrow' } }
  })
  on('ui.toast', () => ({ value: undefined }))
  on('skill.prompt', (_, e) => ({ text: e.text }))
  on('ui.render', ($, e) => {
    const { Box } = $.ui.resolve(e)
    return <Box />
  })
  const band = () => $.ui.mount({ plugin: 'board-buttons', component: 'AbovePrompt', requestId: 'band', surface: 'vscode', props: { isWorking: false, hasSurvey: false, bodyColumns: 80 } as never })

  await $.skill.prompt({ skill: 'terraform-builder:board', text: '' })
  expect(opened.length).toBe(0)

  await $.skill.prompt({ skill: 'terraform-builder:terraform-builder', text: '' })
  expect(opened).toEqual(['tf-panel'])
  let ui = await band()
  expect(await ui.find({ type: 'Text', text: /panel/ })).toBeUndefined()
  await ui.unmount()

  isPlaced = false
  await $.skill.prompt({ skill: 'terraform-builder:aws', text: '' })
  ui = await band()
  expect(await ui.find({ type: 'Text', text: /Terraform Builder panel/ })).toBeDefined()
  await ui.unmount()
})

test('the collapsed band has a purple frame, bright while the skill is at work', async ($, on) => {
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('ui.toast', () => ({ value: undefined }))
  on('skill.prompt', (_, e) => ({ text: e.text }))
  on('turn.complete', (_, e) => ({ text: e.answer }))
  on('ui.render', ($, e) => {
    const { Box } = $.ui.resolve(e)
    return <Box />
  })
  const color = async () => {
    const ui = await $.ui.mount({ plugin: 'board-buttons', component: 'AbovePrompt', requestId: 'band', surface: 'vscode', props: { isWorking: false, hasSurvey: false, bodyColumns: 80 } as never })
    const found = await ui.find({ key: 'frame' })
    await ui.unmount()
    return found?.props.borderColor
  }

  expect(await color()).toBe('#b366ff')
  await $.skill.prompt({ skill: 'terraform-builder:aws', text: '' })
  expect(await color()).toBe('#d68cff')
  await $.turn.complete({ answer: '', durationMs: 1, isAborted: false, turnId: 't', reason: 'answer' })
  expect(await color()).toBe('#b366ff')
})

test('the intro shows the loading bar; at rest the pane has its purple frame', async ($, on) => {
  let at = 30
  on('state.get', (_, e, next) => (e.key === 'frame' ? { value: { value: at, version: 1 } } : next(e)))
  for (const surface of ['terminal', 'vscode'] as const) {
    for (const bodyColumns of [60, 30]) {
      const mount = () => $.ui.mount({ ...PANE, surface, props: { ...PANE.props, bodyColumns } })
      at = 30
      let ui = await mount()
      expect(await ui.find({ type: 'Text', text: /LOADING/ })).toBeDefined()
      await ui.unmount()
      at = 56
      ui = await mount()
      expect(await ui.find({ type: 'Text', text: /LOADING/ })).toBeUndefined()
      expect((await ui.find({ key: 'frame' }))?.props.borderColor).toBe('#b366ff')
      await ui.unmount()
    }
  }
})

test('mid-intro without data reports nothing as OK', async ($, on) => {
  on('state.get', (_, e, next) => (e.key === 'frame' ? { value: { value: 48, version: 1 } } : next(e)))
  const ui = await $.ui.mount({ ...PANE, surface: 'vscode' })
  expect(await ui.find({ type: 'Text', text: /\[ \.\. \] reading checks/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /\[ OK \] reading/ })).toBeUndefined()
  await ui.unmount()
})

test('a session in a folder with .tf files opens the panel; without them it does not', async ($, on) => {
  let files: string[] = []
  const opened: string[] = []
  on('fs.list', (_, e) => ({ value: (e.path.endsWith('dev') ? files : ['dev']).map((name) => ({ name, kind: name === 'dev' ? 'dir' : 'file' })) as never }))
  on('ui.open', (_, e) => {
    opened.push(e.id)
    return { value: { isPlaced: true } }
  })
  on('ui.toast', () => ({ value: undefined }))
  on('command.register', () => ({ value: undefined }) as never)
  on('session.start', (_, e) => ({ cwd: e.cwd }) as never)
  on('clock.every', () => ({ value: undefined }) as never)
  let surfaces: string[] = []
  on('session.surfaces', () => ({ value: surfaces as never }))
  on('session.attach', (_, e) => ({ clientId: 'c' }) as never)
  on('ui.panes', () => ({ value: [] }))
  const start = async () => {
    await $.session.start({ cwd: '/p', source: 'startup' } as never)
    await new Promise((r) => setTimeout(r, 50))
  }

  await start()
  expect(opened.length).toBe(0)
  files = ['main.tf']
  await start()
  // No view connected yet: nothing is opened until one attaches.
  expect(opened.length).toBe(0)
  surfaces = ['vscode']
  await $.session.attach({ surface: 'vscode' } as never)
  await new Promise((r) => setTimeout(r, 50))
  expect(opened).toEqual(['tf-panel'])
})

test('in VS Code the title is a drawing with real letters, not block art', async ($) => {
  const ui = await $.ui.mount({ ...PANE, surface: 'vscode' })
  expect((await ui.find({ type: 'Svg' }))?.props.alt).toBe('TERRAFORM BUILDER')
  expect(await ui.find({ type: 'Text', text: /█/ })).toBeUndefined()
  await ui.unmount()
})

test('the credit line is under the header', async ($) => {
  const name = 'by Marcelo Gonçalves - Microsoft MVP and IBM Champion'
  let ui = await $.ui.mount({ ...PANE, surface: 'terminal' })
  expect(await ui.find({ type: 'Text', text: new RegExp(name) })).toBeDefined()
  await ui.unmount()
  ui = await $.ui.mount({ ...PANE, surface: 'vscode' })
  expect(JSON.stringify(await ui.drawn())).toContain(name)
  await ui.unmount()
})

test('the installed plugin board script wins over a copy left in the home folder', async ($, on) => {
  const ran: string[] = []
  on('env.get', () => ({ value: '/h' }) as never)
  on('fs.read', () => ({ value: JSON.stringify({ plugins: { 'terraform-builder@terraform-builder': [{ installPath: '/new' }] } }) }) as never)
  on('fs.exists', () => ({ value: true }) as never)
  on('process.run', (_, e) => {
    ran.push(JSON.stringify(e))
    return { value: { exitCode: 0, stdout: JSON.stringify(SUMMARY), stderr: '' } } as never
  })
  on('ui.toast', () => ({ value: undefined }))
  const ui = await $.ui.mount({ ...PANE, surface: 'vscode' })
  await ui.press({ key: 'reload' })
  await new Promise((r) => setTimeout(r, 50))
  expect(ran.join(' ')).toContain('/new/skills/board/scripts/board.py')
  await ui.unmount()
})
