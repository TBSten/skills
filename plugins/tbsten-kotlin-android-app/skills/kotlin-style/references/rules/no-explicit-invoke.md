---
id: no-explicit-invoke
tags: [general]
category: functions
detect: candidate
summary: UseCase などの operator invoke は .invoke() を付けずに呼ぶ
---

# no-explicit-invoke

- UseCase などの `operator fun invoke` は `.invoke()` を付けずに、名前付き引数で `useCase(arg = x)` と呼ぶ
- nullable な関数型の `onClick?.invoke()` は対象外 (script も見ない)
- 関数型の引数・プロパティも `content.invoke()` ではなく `content()` と呼ぶ
- 候補を確定するときは呼び先を確かめる。Java のリフレクション (`Method.invoke`) など、operator invoke でないものは指摘しない
