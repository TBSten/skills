---
id: no-else-on-sealed-when
tags: [general]
category: control-flow
detect: candidate
summary: sealed / enum の when に else を書かない
---

# no-else-on-sealed-when

- sealed 型・enum を主語にした `when` に `else` を書かない。全部の分岐を列挙し、分岐が増えたときにコンパイルエラーで気づけるようにする。文法的には通るが、保守性のためにやめる
- 主語が nullable で、列挙した残りが null だけなら `else ->` ではなく `null ->` と明示する
- 候補を確定するときは主語の型を確かめる。主語が `Int` や `String` など閉じていない型なら `else` は必要なので指摘しない
