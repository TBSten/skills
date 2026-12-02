---
type: llm
focus: trace
weight: 1
---

The final review flags the `!!` in selectedProduct, the unsafe `as List<Product>` cast in refresh, and the standard `check(...)` call in select, each tied to its rule (no-not-null-assertion, no-unsafe-cast, no-std-precondition).
