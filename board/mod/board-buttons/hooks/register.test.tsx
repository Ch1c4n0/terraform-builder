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
  expect((await ui.find({ type: 'Text', text: /loading/ }))?.text).toBe('loading…')
  await ui.unmount()
})

test('each tab shows its data', async ($, on) => {
  on('state.get', (_, e, next) => (e.key === 'data' ? { value: { value: { shape: 'summary-2', value: SUMMARY }, version: 1 } } : next(e)))
  for (const surface of ['terminal', 'vscode'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    for (const [id, text] of [['agents', /aws · working/], ['terraform', /validate ✔3 ✘1/], ['costs', /total/], ['overview', /Working now: 1/]] as const) {
      await ui.press({ key: id })
      expect(await ui.find({ type: 'Text', text })).toBeDefined()
    }
    await ui.unmount()
  }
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

  expect(await color()).toBe('#4b2a75')
  await $.skill.prompt({ skill: 'terraform-builder:aws', text: '' })
  expect(await color()).toBe('#d68cff')
  await $.turn.complete({ answer: '', durationMs: 1, isAborted: false, turnId: 't', reason: 'answer' })
  expect(await color()).toBe('#4b2a75')
})
