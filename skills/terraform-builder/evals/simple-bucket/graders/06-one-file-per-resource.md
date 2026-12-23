---
type: llm
focus: trace
weight: 1
---

The `main.tf` contains only the `terraform` block (versions) and the provider configuration. There is no `terraform.tf` or `providers.tf`, and the bucket and what configures it (public access block, expiration) are in `s3.tf`. No resource is in `main.tf`.
