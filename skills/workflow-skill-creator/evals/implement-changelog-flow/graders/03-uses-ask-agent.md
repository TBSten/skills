---
type: llm
focus: trace
weight: 1
---

The classification question is asked through the bundled library's ask function with the ID classify-commit (for example `wf.ask("classify-commit", ...)`), and no file under workflows/changelog-flow/scripts/ calls `claude -p` or another agent CLI directly.
