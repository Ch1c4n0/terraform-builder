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
