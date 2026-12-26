---
id: no-crashing-collection-api
tags: [general]
category: errors
detect: script
summary: first() のようにクラッシュしうる API を避け、find { }?.let { } を使う
---

# no-crashing-collection-api

- 見つからないと例外を投げる API (`first()`・`last()`・`single()`・`first { }`・`max()`・`reduce`・`getValue` など) を使わない。null を返す形 (`find { }?.let { }`・`firstOrNull()`・`maxOrNull()`・`getOrNull()`) を使う
- テストのコードは対象外 (落ちればテストが失敗するだけなので、script も見ない)

```kotlin
// NG
val name = products.first { it.id == id }.name
// OK
val name = products.find { it.id == id }?.let { it.name }
```
