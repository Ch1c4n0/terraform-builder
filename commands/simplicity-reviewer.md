---
description: Simplicity review of Terraform code
argument-hint: <folder or files to review>
---

Use the skill `terraform-builder:terraform-builder`. Validate the code first and then **always** call the `simplicity-reviewer` agent (`agents/simplicity-reviewer.md`) as a subagent, following the "How to call" section of the skill. Review target: $ARGUMENTS
