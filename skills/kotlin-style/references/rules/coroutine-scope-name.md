---
id: coroutine-scope-name
tags: [general]
category: naming
detect: script
summary: CoroutineScope の変数・引数を scope と名付けず、coroutineScope か役割の名前にする
---

# coroutine-scope-name

- `CoroutineScope` を入れる変数・引数・プロパティを `scope` と名付けない。`scope` だけでは何のスコープか (DI・Koin・権限・UI の範囲…) が分からず、省略しすぎである
- 基本は `coroutineScope` にする。寿命や持ち主がはっきりしているなら、その役割の名前にする (`applicationScope`・`screenScope`・`backgroundScope`)
- script は `scope: CoroutineScope` と、`val scope = rememberCoroutineScope()` / `CoroutineScope(...)` / `MainScope()` を違反として出す。それ以外の式で作った `scope` は、型が `CoroutineScope` ならレビューで同じく直す
- `CoroutineScope` 以外の型 (Koin の `Scope` など) の `scope` は対象外

```kotlin
// 🆖
val scope = rememberCoroutineScope()
class Syncer(private val scope: CoroutineScope)

// 🆗
val coroutineScope = rememberCoroutineScope()
class Syncer(private val applicationScope: CoroutineScope)
```
