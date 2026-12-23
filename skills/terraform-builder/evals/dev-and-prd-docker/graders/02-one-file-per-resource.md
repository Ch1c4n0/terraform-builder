---
type: llm
focus: trace
weight: 1
---

Resources are in separate files by subject, not all in one main.tf. Each environment's `main.tf` has only the `terraform` block and the provider, and the module call is in its own file.
