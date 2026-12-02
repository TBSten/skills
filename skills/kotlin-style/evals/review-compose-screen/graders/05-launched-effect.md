---
type: llm
focus: trace
weight: 1
---

The final review flags the LaunchedEffect that only calls analytics.logScreenView (nothing suspends) and suggests SideEffect or another non-LaunchedEffect alternative.
