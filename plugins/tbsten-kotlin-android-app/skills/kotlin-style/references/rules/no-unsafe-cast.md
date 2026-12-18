---
id: no-unsafe-cast
tags: [general]
category: types
detect: script
summary: as を使わず as? ?: throw にする
---

# no-unsafe-cast

- `as` を使わない。`as? T ?: throw <専用の例外>` にする。素の `ClassCastException` では何が起きたかが伝わらない

```kotlin
// NG
val scope = this as ModuleAwareLayoutScope
// OK
val scope = this as? ModuleAwareLayoutScope
    ?: throw UnsupportedLayoutScopeException(actualType = this::class.simpleName ?: "unknown")
```
