domain model (アプリが扱う業務の値: `Item` `ItemId` `UserStatus` など) を書く・変える・使う際は、以下の規約に従うこと。

**`Samples` / `ArbFactory` の基盤をゼロから書かないこと。** setup 済みで、下の「配置先」にある。
model の追加・既存 model の整理・規約のレビューは kotlin-domain-model skill の各モードで行う。

## 1. 置き場所 — `:domain:model` に集める

- domain model は `:domain:model` モジュールに置く。feature・data・ui のモジュールに置かない
- `:domain:model` は、どのモジュールからも参照できる「真ん中」のモジュールにする。feature・data・usecase などは `:domain:model` に依存し、逆向きの依存は作らない
- `:domain:model` は他のプロジェクトモジュールに依存しない (循環参照を作らないため)。外部の依存も、値を表すための純粋なライブラリ (`kotlinx-datetime` など) に留める。Android・Compose・Ktor・DB・DI のライブラリに依存しない
- プロジェクトの規約で `:domain` 1 つにまとめているなら、`:domain:model` を `:domain` に読み替える (testing は `:domain:testing`)

## 2. 何を model にするか

- 画面や API の形ではなく、業務の言葉で型を作る。API のレスポンス (DTO)・DB の Entity は data のモジュールに、画面の状態 (UiState) は feature のモジュールに置き、境界で domain model に変換する
- ID・金額・メールアドレスなど意味のある値は `String` / `Int` のまま渡さず `value class` にする (`ItemId`)
- 状態の種類は `sealed interface` か `enum class` で表す

## 3. Samples と ArbFactory — `:domain:model:testing` に用意する

- `:domain:model` の型ごとに、`:domain:model:testing` に `<型名>Samples` の `object` を置く。`Samples<T>` を継承し、`ArbFactory<T>` を実装する
- 代表値は `val <名前> by representative { ... }` で並べる。enum 以外は `basic` を 1 つ目に必ず置き、他の代表値は `basic.copy(...)` で差分だけを書く。名前は値の特徴を表す (`emptyName` `soldOut`)。enum は各値を代表値にする
- `arbFactory()` は全ての引数を `Arb` から作る。引数の型が domain model なら、その型の `<型名>Samples.arb()` を使う
- テスト・Compose の Preview・Stub で model の値が要るときは、その場で組み立てず `<型名>Samples` から取る

```kotlin
@GenerateArb(Item::class) // KSP を使うときだけ
object ItemSamples : Samples<Item>(), ArbFactory<Item> {
    val basic by representative {
        Item(
            id = ItemIdSamples.basic,
            name = "りんご",
        )
    }
    val emptyName by representative { basic.copy(name = "") }

    override fun arbFactory(): Arb<Item> = itemArb() // KSP を使わないなら arbitrary { Item(id = ItemIdSamples.arb().bind(), ...) }
}

// テスト
val getItemListUseCase = GetItemListUseCase { listOf(ItemSamples.basic) }
checkAll(ItemSamples.arb()) { item -> ... } // 代表値も edge case として試される

// Preview
class ItemProvider : NamedPreviewParameterProvider<Item>(
    builder = { ItemSamples.representatives.forEach { add(it.name to it.value) } },
)
```

- `arb()` は `arbFactory()` の生成器に代表値を edge case として足したものを返す。テストでは `arbFactory()` でなく `arb()` を使う
- `:domain:model:testing` は `:domain:model` と kotest-property だけに依存する。テストからは `testImplementation`、Preview を書く UI のモジュールからは `implementation` (Android の Preview 専用なら `debugImplementation`) で参照する

## 4. Arb の KSP 生成 (setup で KSP を選んだプロジェクトだけ)

- `<型名>Samples` に `@GenerateArb(<型名>::class)` を付けると、`fun <型名>Samples.<型名>Arb(...)` が生成される。`arbFactory()` はそれを呼ぶだけにする
- 生成される関数の引数は、各プロパティの `Arb` (既定値付き) である。一部だけ変えたいときは `ItemSamples.itemArb(name = Arb.constant("固定"))` のように渡す
  - primitive・unsigned・`String`・`kotlin.time` / `java.time` の型・`UUID`・`BigDecimal` は kotest の `Arb` が既定値になる。`List` / `Set` / `Map` と nullable も組み立てる
  - value class は `value.map(::ItemId)`、enum は値ごと、sealed は subclass ごとに `xxxWeight: Int = 1` の重みを持つ (`itemStatusArb(soldOutWeight = 0)` で外す、`onSaleWeight = 8` で 8 倍出す)
  - 型が domain model なら、その `<型名>Samples.arb()` が既定値になる。`Samples` が無い model は同じファイルに関数が生成される
- 自分自身を含む型 (木構造など) と、kotest に `Arb` の無い型の引数には既定値が付かない。`arbFactory()` で深さを抑えた `Arb` を渡す
- 生成された関数を手で書き換えない。足りない型があれば processor (setup が置いたモジュール) の `Builtins` に足す
