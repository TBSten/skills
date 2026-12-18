---
id: less-than-only
tags: [general]
category: control-flow
detect: script
summary: 比較演算子は < と <= だけを使い、数直線の順に並べる
---

# less-than-only

- 比較演算子は `<` と `<=` だけを使い、`>` と `>=` は使わない。左に小さい値、右に大きい値が来るように、数直線の順に並べる

```kotlin
// NG
if (index >= 0 && size > index) { /* ... */ }
// OK
if (0 <= index && index < size) { /* ... */ }
```
