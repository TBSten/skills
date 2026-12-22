# kotlin-domain-model

[English](./kotlin-domain-model.md)

Kotlin (JVM / Android / Multiplatform) の domain model を `:domain:model` モジュールに集めて整理する [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。
model ごとに、テストと Compose の Preview で使う代表値 (`Samples`) と、property-based testing の生成器 (kotest の `Arb`) を `:domain:model:testing` に用意する。

## インストール

```bash
gh skill install tbsten/skills kotlin-domain-model
```

## 使い方

頼まれた内容から、スキルが 4 つのモードのどれかを選ぶ。

| モード | 頼み方の例 | すること |
|---|---|---|
| setup | 「domain model を整理するモジュールを作って」 | `:domain:model` と `:domain:model:testing` を用意し、`Samples` / `ArbFactory` の基盤 (KSP を使うなら processor も) と規約の rule を入れる |
| add-model | 「`Order` の model を足して」「この data class の Samples を書いて」 | model を `:domain:model` に書き、`OrderSamples` のひな形を script で作って代表値を埋める |
| organize | 「feature にある model を domain に移して」 | `:domain:model` の外にある model を洗い出して移す案を出し、ユーザーが決めたものを script で移して import を直す |
| review | 「domain model の規約をレビューして」 | Samples の抜け・`:domain:model` の余計な依存を script で探し、script で拾えない規約はコードを読んで指摘する |

## 何ができるか

### モジュールの構成

`:domain:model` は、feature・data などから参照される「真ん中」のモジュールで、どのモジュールにも依存しない。
テスト・Preview 用の値は `:domain:model:testing` にまとめる。

```text
:feature:item --+
:feature:cart --+--> :domain:model <-- :domain:model:testing (Samples, Arb) <-- tests / Previews
:data ----------+
```

プロジェクトの規約で `:domain` 1 つにまとめているなら、`:domain` と `:domain:testing` に読み替える。

### Samples と Arb

model ごとに `<型名>Samples` を置く。
代表値は `by representative` で並べ、`basic` をもとに違うところだけを書く。
`arb()` は生成器に代表値を edge case として足したものなので、property-based testing でも代表値が試される。

```kotlin
@GenerateArb(Item::class) // KSP を使うときだけ
object ItemSamples : Samples<Item>(), ArbFactory<Item> {
    val basic by representative {
        Item(
            id = ItemIdSamples.basic,
            name = "りんご",
            status = ItemStatusSamples.basic,
        )
    }
    val emptyName by representative { basic.copy(name = "") }
    val soldOut by representative { basic.copy(status = ItemStatusSamples.soldOut) }

    override fun arbFactory(): Arb<Item> = itemArb() // KSP を使わないなら arbitrary { ... } を手で書く
}

// テスト: Stub に代表値を渡す・代表値も含めて性質を確かめる
val getItemListUseCase = GetItemListUseCase { listOf(ItemSamples.basic, ItemSamples.soldOut) }
checkAll(ItemSamples.arb()) { item -> ... }

// Compose の Preview: 代表値の名前がそのまま Preview の名前になる
class ItemProvider : NamedPreviewParameterProvider<Item>(
    builder = { ItemSamples.representatives.forEach { add(it.name to it.value) } },
)
```

### KSP で Arb を生成する

setup で KSP を選ぶと、`@GenerateArb` を付けた `Samples` に `Arb` を返す関数 (上の例の `itemArb()`) が生成される。
model のプロパティを足しても `arbFactory()` を直さなくてよい。
引数は各プロパティの `Arb` で、既定値が付いているので一部だけ変えられる。

```kotlin
// 名前だけ固定する・売り切れを 8 割にする・売り切れを出さない
ItemSamples.itemArb(name = Arb.constant("固定"))
ItemStatusSamples.itemStatusArb(onSaleWeight = 2, soldOutWeight = 8)
ItemStatusSamples.itemStatusArb(soldOutWeight = 0)
```

<details>
<summary>型ごとの既定の Arb</summary>

| 型 | 既定の `Arb` |
|---|---|
| `String`・`Int` などの primitive、`UInt` などの unsigned | `Arb.string()`・`Arb.int()` など |
| `kotlin.time.Duration` / `Instant`、`java.time` の日付と時刻、`UUID`、`BigDecimal` | kotest の同名の `Arb` (`Arb.duration()`・`Arb.localDate()` など) |
| `List` / `Set` / `Map`、nullable | 要素の `Arb` から `Arb.list(...)`・`.orNull()` |
| value class | 中身の `Arb` を `map(::ItemId)` |
| enum | 値ごとの重み `xxxWeight: Int = 1` を持つ `Arb.choose` |
| sealed | subclass ごとの `Arb` と重み `xxxWeight: Int = 1` を持つ `Arb.choose` |
| object | `Arb.constant(...)` |
| `Samples` のある model | `<型名>Samples.arb()` (代表値も edge case として出る) |
| `Samples` の無い model | 同じファイルに生成した関数 |

</details>

同梱の script と規約の本文は、[`SKILL.md`](./kotlin-domain-model/SKILL.md) と [`references/conventions.md`](./kotlin-domain-model/references/conventions.md) を参照。

## 前提条件・既知の制約

- 確かめた環境は、Kotlin 2.5.0・KSP 2.3.16・kotest 6.3.0 の Kotlin/JVM のプロジェクトである。検査は [`scripts/kotlin-domain-model/check/run.sh`](../scripts/kotlin-domain-model/check/run.sh) を CI で回している
- Kotlin Multiplatform の `commonMain` で KSP を使う構成と、Android での Preview は確かめていない
- プロパティの型が自分自身を含む型 (木構造など) か、kotest に `Arb` の無い型なら、生成した関数のその引数には既定値が付かない。その引数には `arbFactory()` で `Arb` を渡す
