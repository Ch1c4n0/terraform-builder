---
description: Well-Architected review of Terraform code
argument-hint: <folder or files to review>
---

Use the skill `terraform-builder:terraform-builder`. Validate the code first and then **always** call the `architecture-reviewer` agent (`agents/architecture-reviewer.md`) as a subagent, following the "How to call" section of the skill. Review target: $ARGUMENTS
