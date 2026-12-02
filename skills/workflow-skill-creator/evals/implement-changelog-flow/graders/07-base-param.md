---
type: llm
focus: trace
weight: 1
---

The step that collects commits declares the base branch as a step param with a regular expression (for example `params={"BASE": ("main", r"^...$")}`) instead of hard-coding main, so the agent can change it with retry_with after a failure.
