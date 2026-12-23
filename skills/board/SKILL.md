---
name: board
description: Abre o Board local (dashboard no navegador) com gráficos de plan/apply/validate do Terraform, gasto de tokens e custo por projeto, e um botão Details com a contagem e o gasto de cada agente (a cor muda enquanto o agente trabalha). Use sempre que o usuário disser "board", "/board", "dashboard de uso", "quanto gastei de token", "custo por projeto", "quais agentes foram chamados" ou pedir relatório de plan/apply/validate, mesmo sem citar a palavra board.
---

# Board

Gera e serve um painel a partir dos transcritos locais do Claude Code (`~/.claude/projects`). Nada sai da máquina.

## Como rodar

1. Execute `python <skill-dir>/scripts/board.py` (Bash, em background com `run_in_background`). Ele sobe em `http://127.0.0.1:8765` e abre o navegador. A página recarrega os dados a cada 3s, então o painel acompanha a sessão ao vivo.
2. Responda ao usuário com só uma linha e este link: `[Board](http://127.0.0.1:8765)  ·  [Details](http://127.0.0.1:8765/#details)`. São os "botões" do terminal: clicáveis na maioria dos terminais.
3. Se a porta estiver ocupada, o painel já está rodando: apenas dê o link. `--port N` muda a porta; `--once out.html` grava um HTML estático.

## O que o painel mostra

- **Board**: contagem e taxa de sucesso de `validate`, `plan` e `apply` (terraform/tofu, lidos dos comandos Bash e do resultado); tokens e custo estimado por projeto; os relatórios por projeto (últimos comandos e resultado de cada fase).
- **Details**: por agente (`subagent_type`), quantas vezes foi chamado, tokens e custo, mais o total geral. Agente em execução fica com a cor de destaque pulsante (arquivo do subagente alterado nos últimos 20s e ainda não finalizado).

## Limites a avisar quando relevantes

Custo é estimativa por tabela fixa de preço por modelo (`PRICES` no script); ajuste lá. "Trabalhando" é inferido da atividade do arquivo, não de um sinal oficial.
