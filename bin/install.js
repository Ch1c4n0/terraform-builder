#!/usr/bin/env node
// Copies the skills into ./.claude/skills of the current project, never into the user's home.
const fs = require('fs'), os = require('os'), path = require('path')

const force = process.argv.includes('--force')
const project = process.cwd()
const fail = (msg) => { console.error(msg); process.exit(1) }

if (fs.realpathSync(project) === fs.realpathSync(os.homedir()))
  fail('This is your home folder: the skills would apply to every project. Run it inside a project folder.')

const target = path.join(project, '.claude', 'skills')
const skills = ['terraform-builder', 'board']
const existing = skills.filter((s) => fs.existsSync(path.join(target, s)))
if (existing.length && !force)
  fail(`Already installed: ${existing.join(', ')}. Use --force to replace (local edits in those folders are lost).`)

for (const s of skills) {
  fs.rmSync(path.join(target, s), { recursive: true, force: true })
  fs.cpSync(path.join(__dirname, '..', 'skills', s), path.join(target, s), {
    recursive: true,
    filter: (src) => !['__pycache__', 'evals'].includes(path.basename(src)),
  })
}
console.log(`Installed ${skills.join(', ')} in ${target}\nOpen Claude Code in this folder and use /terraform-builder or /board.`)
