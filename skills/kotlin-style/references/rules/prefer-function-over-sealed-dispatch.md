---
id: prefer-function-over-sealed-dispatch
tags: [general]
category: control-flow
detect: review
summary: sealed + when の網羅性を活かさないなら関数にする
---

# prefer-function-over-sealed-dispatch

- sealed + `when` の網羅性を活かさないなら、sealed 型を作らずに関数にする。型を作ってそれを 1 箇所の `when` で振り分けるだけなら、関数を直接呼ぶ方が読みやすい

```kotlin
// NG: UiAction を作って dispatch し、受け手の when で振り分けるだけ
dispatch(UiAction.OnItemClick(itemId))

// OK
dispatch.onItemClick(itemId = itemId)
```

- sealed を残してよいのは、分岐の網羅を複数箇所で使う・値として保存や比較をする・列挙そのものに意味がある場合
