---
type: llm
focus: trace
weight: 1
---

In the entry point workflows/changelog-flow/scripts/changelog-flow.py, the lines between flow:begin and flow:end are the executable flow itself: one line per step in order, each written as step("ID") or ask("ID") from lib/flow.py (the classification step uses ask). The flow is not duplicated as a separate comment diagram, the step lines carry no descriptions or params (those are declared as DESC / PARAMS in the step files), and the step implementations live under scripts/steps/.
