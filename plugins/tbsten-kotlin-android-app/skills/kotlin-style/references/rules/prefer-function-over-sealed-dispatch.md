---
id: prefer-function-over-sealed-dispatch
tags: [general]
category: control-flow
detect: candidate
summary: sealed + when の網羅性を活かさないなら関数にする
---

# prefer-function-over-sealed-dispatch

- sealed + `when` の網羅性を活かさないなら、sealed 型を作らずに関数にする。型を作ってそれを 1 箇所の `when` で振り分けるだけなら、関数を直接呼ぶ方が読みやすい
- script は、引数 1 つを受け取ってそれを主語にした `when` で振り分けるだけの、値を返さない関数を候補 (check) で出す。その型が sealed で、呼ぶ側が要素を作って渡し、この `when` でほどくだけなら違反にする。enum や値を表す sealed 型を別の値に写す関数 (`fun label(kind: Kind) = when (kind)`) は対象外

```kotlin
// NG: UiAction を作って dispatch し、受け手の when で振り分けるだけ
dispatch(UiAction.OnItemClick(itemId))

// OK
dispatch.onItemClick(itemId = itemId)
```

- sealed を残してよいのは、分岐の網羅を複数箇所で使う・値として保存や比較をする・列挙そのものに意味がある場合
