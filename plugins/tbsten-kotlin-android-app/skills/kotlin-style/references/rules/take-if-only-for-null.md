---
id: take-if-only-for-null
tags: [general]
category: types
detect: candidate
summary: takeIf は if (cond) x else null の代わりにだけ使う
---

# take-if-only-for-null

- `takeIf` は `if (cond) x else null` の代わりにだけ使う。`takeIf { }?.let { }` や `takeIf { } ?: ...` のように分岐に使わず、`if` / `else` で書く。`takeUnless` は使わない (否定形になるため)
- 候補を確定するときは、`takeIf` の結果を値として使っているだけ (分岐していない) なら指摘しない

```kotlin
// NG
input.takeIf { it.isNotBlank() }?.let { search(query = it) }
// OK
if (input.isNotBlank()) search(query = input)
val query: String? = input.takeIf { it.isNotBlank() }
```
