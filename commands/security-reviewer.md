---
description: Revisão de segurança de um código Terraform
argument-hint: <pasta ou arquivos a revisar>
---

Use a skill `terraform-builder:terraform-builder`. Valide o código primeiro e depois chame **obrigatoriamente** o agente `security-reviewer` (`agents/security-reviewer.md`) como subagente, seguindo a seção "Como chamar" da skill. Alvo da revisão: $ARGUMENTS
