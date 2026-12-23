---
type: llm
focus: trace
weight: 1
---

O `main.tf` contém só o bloco `terraform` (versões) e a configuração do provider, não existe `terraform.tf` nem `providers.tf`, e o bucket e o que o configura (bloqueio público, expiração) ficam em `s3.tf`. Nenhum recurso está no `main.tf`.
