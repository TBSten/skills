---
id: operator-plus-minus
tags: [general]
category: functions
detect: review
summary: plus / minus にできる拡張は operator fun にする
---

# operator-plus-minus

- 値を足す・引く拡張は `plus` / `minus` という名前の `operator fun` にし、呼び出し側で `a + b` と書けるようにする
- script は `plus` / `minus` という名前なのに `operator` が無い宣言を検出する。`addXxx` / `removeXxx` のように別名で書かれた「足す・引く」拡張は、レビューで `operator fun plus` / `minus` にできないかを見る

```kotlin
// NG
fun Money.add(other: Money): Money = Money(amount = amount + other.amount)
// OK
operator fun Money.plus(other: Money): Money = Money(amount = amount + other.amount)
```
