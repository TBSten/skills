---
id: no-pair-triple
tags: [general]
category: types
detect: script
summary: 複数の値を Pair / Triple で渡さず、目的に合う型や Action を使う
---

# no-pair-triple

- 複数の値を `Pair` / `Triple` で渡さない。中身の意味が `first` / `second` からは読めない。目的に合う型 (例: 開始日と終了日なら `LocalDateRange`) や、画面のイベントなら Action を使う
- `mapOf(key to value)` の `to` は対象外 (script も見ない)
- Preview の名前付きの値 (`NamedPreviewParameterProvider` の `"名前" to 値`、`PreviewRootScope` の `hints`) は対象外。script は `PreviewParameterProvider`・`PreviewRootScope`・`PreviewParameterFactory`・`PreviewChoiceEditor` が出てくるファイルを見ない

```kotlin
// NG
fun search(period: Pair<LocalDate, LocalDate>)
// OK
fun search(period: LocalDateRange)
```
