---
name: board
description: Opens the local Board (browser dashboard) with Terraform plan/apply/validate charts, token spend and cost per project, and a Details button with the call count and spend of each agent (the color changes while the agent is working). Use whenever the user says "board", "/board", "usage dashboard", "how much token did I spend", "cost per project", "which agents were called", or asks for a plan/apply/validate report, even without mentioning the word board.
---

# Board

Generates and serves a dashboard from the local Claude Code transcripts (`~/.claude/projects`). Nothing leaves the machine.

## How to run it

1. Run `python <skill-dir>/scripts/board.py` (Bash, in background with `run_in_background`). It starts at `http://127.0.0.1:8765` and opens the browser. The page reloads the data every 3s, so the dashboard follows the live session.
2. Reply to the user with only one line and this link: `[Board](http://127.0.0.1:8765)  ·  [Details](http://127.0.0.1:8765/#details)`. These are the terminal "buttons": clickable in most terminals.
3. If the port is busy, the dashboard is already running: just give the link. `--port N` changes the port; `--once out.html` writes a static HTML file.

## What the dashboard shows

- **Board**: count and success rate of `validate`, `plan` and `apply` (terraform/tofu, read from the Bash commands and their results); tokens and estimated cost per project; the reports per project (latest commands and the result of each phase).
- **Agents called by each project**: for each request the person typed, which agents ran and how many times. The Dashboard shows the last 3 requests of each project; Reports shows all of them.
- **Details**: per agent (`subagent_type`), how many times it was called, tokens and cost, plus the overall total. A running agent gets the pulsing highlight color (its subagent file changed in the last 20s and not finished yet).

- **Reports**: under each project name, a diagram of the resources in its `.tf` files with official cloud icons. Each diagram has buttons to download it as a PNG image or a draw.io file. If the page says the icons are missing, tell the user about `python <skill-dir>/scripts/board.py --icons` (downloads the vendors' packs; their terms apply) and run it only if they agree.

## Limits to mention when relevant

Cost is an estimate from a fixed price table per model (`PRICES` in the script); adjust it there. "Working" is inferred from file activity, not from an official signal.
