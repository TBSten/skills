---
type: llm
focus: trace
weight: 1
---

The assistant runs the skill's bundled scripts/setup.py with --module-dir pointing at the shared module and --max 4 (without --auto-generate, since the user did not ask for generation on every compile), instead of writing cartesianProduct functions or Gradle tasks by hand.
