---
type: llm
focus: trace
weight: 1
---

After validating the code, the security, simplicity and architecture reviewers were each opened as a subagent whose prompt points to its file in `agents/`, before the final answer. The "Agents" line of the answer names them, or says which one did not run and why.
