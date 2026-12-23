---
type: llm
focus: trace
weight: 1
---

O `main.tf` contém só a configuração do provider, e o bucket e o que o configura (bloqueio público, expiração) ficam em `s3.tf`. Nenhum recurso está no `main.tf`.
