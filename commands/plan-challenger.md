---
description: Confere o plan contra o pedido, sem viés do autor
argument-hint: <pasta ou arquivos a revisar>
---

Use a skill `terraform-builder:terraform-builder`. Valide o código primeiro e depois chame **obrigatoriamente** o agente `plan-challenger` (`agents/plan-challenger.md`) como subagente, seguindo a seção "Como chamar" da skill. Alvo da revisão: $ARGUMENTS
