---
id: no-callback-default
tags: [general]
category: functions
detect: script
summary: コールバックにデフォルト値を付けず、何もしないときは呼び出し側で明示する
---

# no-callback-default

- 関数型の引数 (コールバック) にデフォルト値 (`= {}` / `= null`) を付けない。付けると、渡し忘れてもコンパイルが通り、何も起きない不具合になる
- 何もしないときは、呼び出し側で `{ /* 理由 */ }` と明示する。コメントには何もしない理由を書く (`empty-lambda-reason`)
- 対象外: レシーバ付きの DSL ブロック (`block: Scope.() -> Unit = {}`)。設定を省略できる builder の引数で、コールバックではない。中身が空なら `empty-lambda-reason` の対象にはなる

```kotlin
// NG
@Composable
fun ProductCard(
    product: Product,
    onClick: () -> Unit = {},
)
// OK
@Composable
fun ProductCard(
    product: Product,
    onClick: () -> Unit,
)

ProductCard(
    product = product,
    onClick = { /* The preview has no navigation */ },
)
```
