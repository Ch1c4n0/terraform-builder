---
name: board
description: Opens the Terraform Builder Board for GitHub Copilot CLI, with a browser dashboard of tokens and usage (AIU) per project and per day, threads, plan/apply/validate, telemetry for the 13 specialist agents and the final conclusions. Use when the user says "board", "usage dashboard", "how much did I spend", "usage per project" or "which agents were called".
---

# Board (Copilot)

Reads the local Copilot CLI sessions in `~/.copilot/session-state/*/events.jsonl`. Nothing leaves the machine.

1. Generate the page: `python <skill-folder>/scripts/board_copilot.py --once ~/.copilot/board.html` (use `--view agentes` or `--view reports` to open directly on another screen).
2. Open it in the browser: `start "" "%USERPROFILE%\.copilot\board.html"` on Windows, `open` on macOS, `xdg-open` on Linux.
3. Reply with one line and the file path.

Only sessions where the Terraform Builder skill was loaded are included. Usage appears in AIU, Copilot's unit, not in dollars.
