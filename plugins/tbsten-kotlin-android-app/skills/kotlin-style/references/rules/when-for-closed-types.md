---
id: when-for-closed-types
tags: [general]
category: control-flow
detect: candidate
summary: enum / sealed の分岐は if ではなく網羅性の効く when で書く
---

# when-for-closed-types

- enum・sealed 型の値で分岐するときは、`if (x is A)` や `if (x == Color.Red)` ではなく、網羅性の効く `when` で書く。要素が増えたときにコンパイルエラーで気づけるようにする (`else` を書かないことは `no-else-on-sealed-when`)
- 候補を確定するときは、比べている値の型が enum・sealed 型かを確かめる。それ以外の型なら指摘しない

```kotlin
// NG
val label = if (state is UiState.Loading) "..." else state.title
// OK
val label = when (state) {
    is UiState.Loading -> "..."
    is UiState.Success -> state.title
    is UiState.Error -> state.message
}
```
