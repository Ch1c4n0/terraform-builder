---
description: Checks the plan against the request, without the author's bias
argument-hint: <folder or files to review>
---

Use the skill `terraform-builder:terraform-builder`. Validate the code first and then **always** call the `plan-challenger` agent (`agents/plan-challenger.md`) as a subagent, following the "How to call" section of the skill. Review target: $ARGUMENTS
