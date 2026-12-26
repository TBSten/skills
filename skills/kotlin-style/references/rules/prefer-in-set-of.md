---
id: prefer-in-set-of
tags: [general]
category: control-flow
detect: script
summary: 同じ値を == で複数の候補と比べて || でつながず、in setOf(...) で書く
---

# prefer-in-set-of

- 同じ値を `==` で 2 つ以上の候補と比べて `||` でつなぐときは、`x in setOf(a, b)` で書く
- 否定 (`x != a && x != b`) は `x !in setOf(a, b)` で書く
- 候補のまとまりに名前が付けられる (「画像の拡張子」「終わった状態」など) なら、集合を `private val` に出して名前を付ける。読む人が意味で読めて、呼ぶたびに集合を作らずに済む
- `when` の条件に書くときは、subject 付きの `when (x) { a, b -> }` にする
- enum / sealed の値ごとに違うことをするなら `when` で書く ([`when-for-closed-types`](./when-for-closed-types.md))。いくつかの値のどれかかを知りたいだけなら `in setOf(...)` でよい
- 候補に `null` を含むときは対象外。`isNullOrEmpty()` などの専用の関数を使う
- `setOf(...)` の引数も 1 行に 1 つずつ書く ([`one-argument-per-line`](./one-argument-per-line.md))
- script は、同じ左辺を `==` と `||` (または `!=` と `&&`) で 2 回以上つないだ式を拾う。右辺はリテラル・名前 (`Status.Done` など) のときだけ見る

```kotlin
// 🆖
if (extension == "png" || extension == "jpg" || extension == "gif") { /* ... */ }
if (status != Status.Done && status != Status.Canceled) { /* ... */ }
when {
    key == "a" || key == "b" -> onLetter()
    else -> onOther()
}

// 🆗
private val ImageExtensions = setOf(
    "png",
    "jpg",
    "gif",
)

private val FinishedStatuses = setOf(
    Status.Done,
    Status.Canceled,
)

if (extension in ImageExtensions) { /* ... */ }
if (status !in FinishedStatuses) { /* ... */ }
when (key) {
    "a", "b" -> onLetter()
    else -> onOther()
}
```
