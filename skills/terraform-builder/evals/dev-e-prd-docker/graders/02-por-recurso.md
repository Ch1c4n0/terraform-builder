---
type: llm
focus: trace
weight: 1
---

Os recursos ficam em arquivos separados por assunto, e não todos num main.tf. O `main.tf` de cada ambiente tem só `terraform` e o provider, e a chamada do módulo fica em arquivo próprio.
