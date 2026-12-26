---
id: prefer-function-reference
tags: [general]
category: functions
detect: script
summary: 値を渡すだけのラムダは関数参照にする
---

# prefer-function-reference

- ラムダが受け取った値をそのまま 1 つの関数に渡すだけなら、関数参照にする。`named-arguments` より優先する

```kotlin
// NG
products.map { toEntity(it) }
dto?.let { Mapper.toEntity(it) }
// OK
products.map(::toEntity)
dto?.let(Mapper::toEntity)
```
