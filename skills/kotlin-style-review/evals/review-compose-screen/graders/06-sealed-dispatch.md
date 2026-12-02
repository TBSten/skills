---
type: llm
focus: trace
weight: 1
---

The final review points out that ProductListAction is only dispatched and switched on in a single when, and suggests replacing it with plain functions (e.g. onItemClick(productId = ...)) per prefer-function-over-sealed-dispatch.
