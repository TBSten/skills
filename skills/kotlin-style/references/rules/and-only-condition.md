---
id: and-only-condition
tags: [general]
category: control-flow
detect: candidate
summary: 複合条件は && で書ける形にする
---

# and-only-condition

- 複合条件は `&&` で書ける形にする。`||` が出てきたら、早期 return に分ける・`when` にする・両方を言い表す肯定形の名前を付ける、のどれかで書き直せないかを考える
- 候補を確定するときは、書き直した方が読みやすくなるかで判断する。`||` のままが一番明快なら指摘しない

```kotlin
// NG
if (user == null || user.isBanned) return
// OK
if (user == null) return
if (user.isBanned) return
```
