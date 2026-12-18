---
id: one-argument-per-line
tags: [general]
category: format
detect: script
summary: 引数・パラメータが 2 つ以上なら 1 行に 1 つずつ書く
---

# one-argument-per-line

- 関数の宣言・呼び出し・コンストラクタで、引数 (パラメータ) が 2 つ以上なら 1 行に 1 つずつ書き、末尾カンマを付ける

```kotlin
// NG
fun price(base: Int, tax: Int): Int = calc(base, tax)
// OK
fun price(
    base: Int,
    tax: Int,
): Int = calc(
    base = base,
    tax = tax,
)
```
