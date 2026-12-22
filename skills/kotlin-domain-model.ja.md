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
| organize | 「feature にある model を domain に移して」 | `:domain:model` の外にある model を洗い出し、移すものを決めて、script で移して import を直す |
| review | 「domain model の規約をレビューして」 | Samples の抜け・`:domain:model` の余計な依存を script で探し、script で拾えない規約はコードを読んで指摘する |

## モジュールの構成

`:domain:model` は、feature・data などから参照される「真ん中」のモジュールである。
どのモジュールにも依存しないので、循環参照が起きない。
テスト・Preview 用の値は `:domain:model:testing` にまとめる。

```text
:feature:item --+
:feature:cart --+--> :domain:model <-- :domain:model:testing (Samples, Arb) <-- tests / Previews
:data ----------+
```

プロジェクトの規約で `:domain` 1 つにまとめているなら、`:domain` と `:domain:testing` に読み替える。

## Samples と Arb

model ごとに `<型名>Samples` を置く。
代表値は `by representative` で並べ、`basic` をもとに違うところだけを書く。
`arb()` は `arbFactory()` の生成器に代表値を edge case として足したものなので、property-based testing でも代表値 (下の例の `basic` や `emptyName`) が試される。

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

## KSP で Arb を生成する

setup で KSP を選ぶと、`@GenerateArb` を付けた `Samples` に `Arb` を返す関数が生成される。
model のプロパティを足しても `arbFactory()` を直さなくてよい。
引数は各プロパティの `Arb` で、既定値が付いているので一部だけ変えられる。

```kotlin
// 生成される関数 (抜粋)
fun ItemSamples.itemArb(
    id: Arb<ItemId> = ItemIdSamples.arb(),
    name: Arb<String> = Arb.string(),
    status: Arb<ItemStatus> = ItemStatusSamples.arb(),
): Arb<Item> = arbitrary { Item(id = id.bind(), name = name.bind(), status = status.bind()) }

fun ItemIdSamples.itemIdArb(value: Arb<String> = Arb.string()): Arb<ItemId> = value.map(::ItemId)

fun ItemStatusSamples.itemStatusArb(
    onSale: Arb<ItemStatus.OnSale> = ItemStatusSamples.onSaleArb(),
    soldOut: Arb<ItemStatus.SoldOut> = ItemStatusSamples.soldOutArb(),
    onSaleWeight: Int = 1,
    soldOutWeight: Int = 1,
): Arb<ItemStatus> = Arb.choose(onSaleWeight to onSale, soldOutWeight to soldOut)

// 使う側: 名前だけ固定する・売り切れを 8 割にする・売り切れを出さない
ItemSamples.itemArb(name = Arb.constant("固定"))
ItemStatusSamples.itemStatusArb(onSaleWeight = 2, soldOutWeight = 8)
ItemStatusSamples.itemStatusArb(soldOutWeight = 0)
```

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

プロパティの型が自分自身を含む型 (木構造など) か、kotest に `Arb` の無い型なら、その引数には既定値が付かない。
その引数には `arbFactory()` で `Arb` を渡す。自分自身を含む型なら、深さを抑えた `Arb` にする。

## organize の流れ

[`inventory.py`](./kotlin-domain-model/scripts/inventory.py) が `:domain:model` の外にある model を、使っているモジュールと一緒に出す。

```text
shared Shop :feature:item feature/item/src/main/kotlin/.../Shop.kt:4 used_by=:feature:home
layer ItemListUiState :feature:item feature/item/src/main/kotlin/.../ItemListUiState.kt:7 used_by=-
```

- `shared` は他のモジュールからも使われている型で、移す候補の筆頭である
- `layer` は `Dto`・`UiState` など層の言葉で終わる型で、ふつうは元の層に残す
- 何を移すかは AI が案を出し、ユーザーが決める

移すのは [`move_model.py`](./kotlin-domain-model/scripts/move_model.py) が行う。
package 行・import・同じ package からの参照を直し、`:domain:model` への依存が足りないモジュールを教える。

## 同梱ファイル

| ファイル | 内容 | 置き場所 |
|---|---|---|
| [`Samples.kt`](./kotlin-domain-model/assets/kotlin/Samples.kt) | 代表値を並べる基底クラス (`by representative`・`representatives`) | `:domain:model:testing` |
| [`ArbFactory.kt`](./kotlin-domain-model/assets/kotlin/ArbFactory.kt) | `Arb` を作る interface と、代表値を edge case に足す `arb()` | `:domain:model:testing` |
| [`GenerateArb.kt`](./kotlin-domain-model/assets/kotlin/GenerateArb.kt) | KSP 生成の目印の注釈 (KSP を使うときだけ) | `:domain:model:testing` |
| [`assets/ksp/`](./kotlin-domain-model/assets/ksp/) | `Arb` を生成する KSP processor (KSP を使うときだけ) | processor モジュール |
| [`references/conventions.md`](./kotlin-domain-model/references/conventions.md) | 規約の本文。setup が配置先の表を足して `.claude/rules/kotlin-domain-model.md` にする | rule |

## 同梱の script

| script | 使うモード | すること |
|---|---|---|
| [`setup.py`](./kotlin-domain-model/scripts/setup.py) | setup | 基盤のコード・processor・rule を置く。2 回目に実行しても何も変えない。手で直したファイルは、`--force` を付けたときだけ上書きする |
| [`scaffold_samples.py`](./kotlin-domain-model/scripts/scaffold_samples.py) | add-model / setup | model の引数から `<型名>Samples` のひな形を書く。KSP の有無で形を変え、決められない値は `TODO` にして一覧で返す |
| [`inventory.py`](./kotlin-domain-model/scripts/inventory.py) | organize | `:domain:model` の外にある model と、それを使うモジュールを出す |
| [`move_model.py`](./kotlin-domain-model/scripts/move_model.py) | organize | model のファイルを `:domain:model` に移し、プロジェクト中の参照を直す |
| [`check.py`](./kotlin-domain-model/scripts/check.py) | review | Samples の抜け・`basic` の抜け・手書きの `arbFactory()` の引数の漏れ・`:domain:model` の framework への import と他モジュールへの依存を探す |

## 検証状況

[`scripts/kotlin-domain-model/check/run.sh`](../scripts/kotlin-domain-model/check/run.sh) (CI は [`.github/workflows/kotlin-domain-model-check.yml`](../.github/workflows/kotlin-domain-model-check.yml)) で、次を確かめている。

- Kotlin 2.5.0・KSP 2.3.16・kotest 6.3.0 の Kotlin/JVM のプロジェクトで、setup.py が置いた基盤と processor がビルドでき、生成された `Arb` を使うテストが通る
- 確かめた型は、「KSP で Arb を生成する」の表のすべての種類と、自分自身を含む data class と sealed
- scaffold_samples.py の出力が、KSP あり・なしのそれぞれで期待どおりになり、コンパイルできる
- check.py が、違反の無いプロジェクトでは 0 件を返し、Samples の抜け・framework の import・他モジュールへの依存を入れると検出する
- inventory.py が他モジュールから使われる型と層の型を見分け、move_model.py で移したあとにビルドとテストが通る

Kotlin Multiplatform の `commonMain` で KSP を使う構成と、Android での Preview は確かめていない。
