---
type: llm
focus: trace
weight: 1
---

The entry point workflows/changelog-flow/scripts/changelog-flow.py starts with a flow diagram comment between flow:begin and flow:end that names every step, and its body only calls the steps in order while the step implementations live under scripts/steps/.
