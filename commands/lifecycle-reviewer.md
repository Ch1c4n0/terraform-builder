---
description: Review of what the plan will destroy or recreate
argument-hint: <folder or files to review>
---

Use the skill `terraform-builder:terraform-builder`. Validate the code first and then **always** call the `lifecycle-reviewer` agent (`agents/lifecycle-reviewer.md`) as a subagent, following the "How to call" section of the skill. Review target: $ARGUMENTS
