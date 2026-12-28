---
id: no-redundant-suffix
tags: [general]
category: naming
detect: candidate
summary: XxxValue・XxxIfNeeded のような冗長な接尾辞を付けず、必要なら入れ子の名前にする
---

# no-redundant-suffix

- 意味を足さない接尾辞を付けない
  - `XxxValue` は付けない (`PriceValue` → `Price`)
  - 前置詞句のような長い名前は入れ子にする (`DeepLinkDestination` → `DeepLink.Destination`)
  - `getOrCreateXxxIfNeeded` の `IfNeeded` は不要 (`getOrCreate` が既に「必要なら作る」を表す)
- script は `...Value` で終わる型名と `...IfNeeded` で終わる関数名を候補として出す。総称型の型引数 (`<Value>`) や、値そのものを表す変数名 (`rawValue`) はレビューで判断する
- 候補の確かめ方: 接尾辞を外しても意味が変わらない、または型・名前空間で既に表されているなら違反
