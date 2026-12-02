---
id: no-newline-concat
tags: [general]
detect: script
summary: 複数行の文字列は trimIndent / buildString
---

# no-newline-concat

- 複数行の文字列は `"""...""".trimIndent()` で書き、組み立ては `buildString` / `buildList` を使う。`"...\n" + "..."` の連結は使わない
