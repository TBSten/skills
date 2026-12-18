---
id: prefer-sealed-interface
tags: [general]
category: types
detect: review
summary: 閉じた分類は sealed interface + data object
---

# prefer-sealed-interface

- 閉じた分類は `sealed interface` で書き、状態を持たない要素は `data object` にする。共通の状態を持たせたいときだけ `sealed class`
