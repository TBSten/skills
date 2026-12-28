---
id: no-deep-if-nesting
tags: [general]
category: control-flow
detect: script
summary: 1 つの関数の中で if を 3 段以上ネストさせない
---

# no-deep-if-nesting

- 1 つの関数の中で `if` を 3 段以上ネストさせない。2 段までにする
- 3 段目が要りそうになったら、次のどれかで浅くする
  - 前提を満たさないときに早く抜ける (`?: return`・`if (...) return`。[`early-return`](./early-return.md))
  - 条件を `&&` でまとめる
  - 内側を、していることの名前を付けた private 関数に出す ([`extract-private-functions`](./extract-private-functions.md))
  - enum / sealed で分けているなら `when` にする ([`when-for-closed-types`](./when-for-closed-types.md))
- `else if` は同じ段として数える。ネストではない
- ラムダ (`forEach { }` など) の中の `if` も、外の関数の段に足して数える
- script は、`{ }` で囲んだ `if` / `else` の本体の中にある `if` を数え、3 段目の `if` を違反として出す。`{ }` を書かない本体 (`if (a) if (b) x`) は数えない

```kotlin
// 🆖
fun submit(form: Form?) {
    if (form != null) {
        if (form.isValid) {
            if (form.agreed) {
                repository.save(form)
            }
        }
    }
}

// 🆗
fun submit(form: Form?) {
    if (form == null) return
    if (form.isValid && form.agreed) {
        repository.save(form)
    }
}
```
