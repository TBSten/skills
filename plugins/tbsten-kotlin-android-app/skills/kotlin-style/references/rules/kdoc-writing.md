---
id: kdoc-writing
tags: [general]
category: comments
detect: review
summary: KDoc はメソッドごとに書き、すぐ嘘になる説明を書かず、リネームで直し、図は ```txt に書く
---

# kdoc-writing

- メソッド (関数・プロパティ) の説明は、そのメソッドの KDoc に書く。クラスの KDoc にメソッドごとの説明を並べない
- クラスに書くと、メソッドを変えたときに直し忘れ、IDE でメソッドにカーソルを当てても説明が出ない
- クラスの KDoc には、クラス全体の役割・使い方・不変条件だけを書く
- 設計が変わればすぐ嘘になる説明は書かない。呼び出し元の一覧・中で使っているクラス名・実装の手順・「今は〜だけ対応」のような現状の列挙は、コードが変わっても KDoc は直されず、誤った説明として残る。変わりにくい契約 (何を受け取り、何を返し、何を保証するか) を書く
- リネームしたら KDoc も直す。`[OldName]` の参照や、文中の古い名前・古い引数名を残さない。差分のレビューでは、リネームされた名前が KDoc やコメントに残っていないかを探す
- 図 (状態遷移・データの流れ・レイアウトの目安など) は KDoc の ```` ```txt ```` ブロックに書く。言語の付いていないコードブロックや、ただのインデントで描かない

```kotlin
// NG
/**
 * Cart repository.
 * add() adds an item. remove() removes the item and recalculates the total.
 */
interface CartRepository {
    fun add(item: Item)
    fun remove(itemId: ItemId)
}

// OK
/** Keeps the items the user is about to buy. */
interface CartRepository {
    /** Adds [item]. Adding the same item again increases its quantity. */
    fun add(item: Item)

    /** Removes the item and recalculates the total. */
    fun remove(itemId: ItemId)
}
```

図の例:

````kotlin
/**
 * Moves through the checkout steps.
 *
 * ```txt
 * Cart ──▶ Address ──▶ Payment ──▶ Done
 *   ▲                     │
 *   └──── back ───────────┘
 * ```
 */
class CheckoutFlow
````
