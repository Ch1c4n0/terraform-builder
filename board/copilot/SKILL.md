---
name: board
description: Abre o Board do Terraform Builder para o GitHub Copilot CLI, com painel no navegador com tokens e consumo (AIU) por projeto e por dia, threads, plan/apply/validate, telemetria dos 13 agentes especialistas e as conclusões finais. Use quando o usuário disser "board", "dashboard de uso", "quanto gastei", "consumo por projeto" ou "quais agentes foram chamados".
---

# Board (Copilot)

Lê as sessões locais do Copilot CLI em `~/.copilot/session-state/*/events.jsonl`. Nada sai da máquina.

1. Gere a página: `python <pasta-da-skill>/scripts/board_copilot.py --once ~/.copilot/board.html` (use `--view agentes` ou `--view reports` para abrir direto em outra tela).
2. Abra no navegador: `start "" "%USERPROFILE%\.copilot\board.html"` no Windows, `open` no macOS, `xdg-open` no Linux.
3. Responda com uma linha e o caminho do arquivo.

Só entram sessões em que a skill Terraform Builder foi carregada. O consumo aparece em AIU, a unidade do Copilot, não em dólares.
