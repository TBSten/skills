---
id: named-arguments
tags: [general]
category: functions
detect: review
summary: 名前付き引数を基本にする
---

# named-arguments

- 呼び出しでは名前付き引数を基本にする。位置引数は何を渡しているかが分かりにくい。迷ったら付ける
- 付けなくてよいもの: Java のメソッド呼び出し (名前付き引数が使えない)、引数が 1 つで関数名から意味が明らか (`listOf(a, b)`・`println(x)`・`require` 系の自前関数など)、末尾のラムダ
- 値を渡すだけのラムダは名前付き引数ではなく関数参照にする (`prefer-function-reference`)
- 指摘は「意味が読み取れない位置引数」(`true` / `null` / 数値リテラル、同じ型が並ぶ引数) を優先する

```kotlin
// NG
Item(id, name, true, null)
// OK
Item(id = id, name = name, isPinned = true, parent = null)
```
