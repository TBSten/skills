---
id: conditional-transform-if
tags: [general]
category: naming
detect: review
summary: 条件付きで変換する拡張は、標準関数名に If を付けた名前にする (mapIf・mapValuesIf)
---

# conditional-transform-if

- 条件を満たす要素だけを変換する拡張は、元にした標準関数の名前に `If` を付ける。例: `mapIf`・`mapValuesIf`
- 標準関数と同じ名前の並びにそろえると、何をする関数か名前だけで分かる。`transformWhen`・`updateMatching` のような独自の名前にしない

```kotlin
inline fun <T> List<T>.mapIf(
    predicate: (T) -> Boolean,
    transform: (T) -> T,
): List<T> = map { item ->
    if (predicate(item)) transform(item) else item
}
```
