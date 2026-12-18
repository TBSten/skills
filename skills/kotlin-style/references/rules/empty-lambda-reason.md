---
id: empty-lambda-reason
tags: [general]
category: comments
detect: script
summary: 空のラムダには、何もしない理由をコメントで書く
---

# empty-lambda-reason

- 空のラムダ `{}` を置かない。何もしない理由をコメントで書く。読む人は「書き忘れ」か「わざと何もしない」かを区別できない
- `no-op` / `do nothing` / `何もしない` のように、何もしないことだけを書いたコメントも違反。なぜ何もしないのか (仕様・前提) を書く
- 引数のデフォルト値の `= {}` は `no-callback-default` で指摘する

```kotlin
// NG
Button(onClick = {})
Button(onClick = { /* no-op */ })
// OK
Button(onClick = { /* The current spec does nothing on tap */ })
```
