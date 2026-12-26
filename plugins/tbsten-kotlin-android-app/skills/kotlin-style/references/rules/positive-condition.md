---
id: positive-condition
tags: [general]
category: control-flow
detect: script
summary: 否定形の条件 (!x) を避け、肯定形で書く
---

# positive-condition

- 条件に `!x` を使わず、肯定形で書く。標準の対になる関数 (`isNotEmpty()`・`isNotBlank()`・`none { }`) を使うか、肯定形の名前のプロパティ・関数を用意する
- `!=`・`!in`・`!is` と、フラグを反転するだけの代入 (`expanded = !expanded`) は対象外 (script も見ない)

```kotlin
// NG
if (!list.isEmpty()) { /* ... */ }
if (!isLoading) { /* ... */ }
// OK
if (list.isNotEmpty()) { /* ... */ }
if (isIdle) { /* ... */ }
```
