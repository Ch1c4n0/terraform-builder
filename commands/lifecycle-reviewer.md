---
description: Revisão do que o plan vai destruir ou recriar
argument-hint: <pasta ou arquivos a revisar>
---

Use a skill `terraform-builder:terraform-builder`. Valide o código primeiro e depois chame **obrigatoriamente** o agente `lifecycle-reviewer` (`agents/lifecycle-reviewer.md`) como subagente, seguindo a seção "Como chamar" da skill. Alvo da revisão: $ARGUMENTS
