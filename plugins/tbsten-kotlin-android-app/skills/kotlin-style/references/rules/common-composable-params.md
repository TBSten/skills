---
id: common-composable-params
tags: [compose]
category: compose
detect: review
summary: 共通 Composable に使われない引数を出さず、種類で引数が違うならレイアウトだけを共通化する
---

# common-composable-params

- 共通 Composable には、どの呼び出し元でも使われる引数だけを出す。一部の呼び出し元でしか使わない引数、常に同じ値・`null`・空ラムダで渡される引数は出さない
- 種類ごとに必要な引数が違うなら、共通 Composable に引数を足し続けない。並べ方 (レイアウト) だけを slot (`@Composable () -> Unit`) で受ける共通 Composable にし、種類ごとの Composable がそれを使う
- 見分け方: `isXxx: Boolean` や nullable の引数で中の表示を切り替えている、呼び出し元ごとに渡さない引数がある

```kotlin
// NG: 種類ごとの引数が積み上がる
@Composable
fun ItemRow(
    title: String,
    price: Int?,
    badge: String?,
    showFavorite: Boolean,
    onFavoriteClick: (() -> Unit)?,
)

// OK: レイアウトだけを共通化する
@Composable
fun ItemRowLayout(
    title: @Composable () -> Unit,
    trailing: @Composable () -> Unit,
)

@Composable
fun ProductRow(
    product: Product,
    onFavoriteClick: () -> Unit,
) {
    ItemRowLayout(
        title = { Text(text = product.name) },
        trailing = { FavoriteButton(onClick = onFavoriteClick) },
    )
}
```
