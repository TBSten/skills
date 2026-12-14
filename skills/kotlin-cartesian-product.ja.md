# kotlin-cartesian-product

[English](./kotlin-cartesian-product.md)

Kotlin / Kotlin Multiplatform のモジュールで、型安全な `cartesianProduct(...)` (直積・全組み合わせ) を使えるようにする Claude Code スキル。
関数は手で書かず、Gradle の script plugin が build のたびに 2〜N 個分の overload を生成する。

## クイックスタート

### 1. スキルをインストール:

```bash
gh skill install tbsten/skills kotlin-cartesian-product
```

### 2. AI エージェントに依頼:

```
shared モジュールで cartesianProduct(sequenceA, sequenceB) みたいな全組み合わせを作る関数を使えるようにして。
```

スキルがモジュールと package を推測して確認し、同梱の setup script で Gradle の設定を入れる。

## 使い方

次のような依頼でスキルが発動する。

- 「cartesianProduct を使えるようにして」
- 「複数のリストの全組み合わせを型安全に作りたい」
- 「for のネストで直積を作っているのをやめたい」
- 「tuple と同じ要領で cartesianProduct をアリティ別に生成して」

確認されるのは次の 4 つである。

| 項目 | 既定値 |
|---|---|
| 対象モジュール | プロジェクトから推測 (KMP は `commonMain` に入る) |
| package | モジュールの既存 package から推測 |
| 最大で何個の Sequence / Iterable を受けるか | 6 (2〜20) |
| Tuple を返す overload (4 個以上) | モジュールに [kotlin-tuple](./kotlin-tuple.ja.md) の Tuple があれば使う |

## 生成される関数

2〜最大個数のそれぞれについて、次の overload が生成される。引数名は kotlin-tuple に合わせて `first`, `second`, ... である。

| 入力 | `transform` あり | `transform` なし |
|---|---|---|
| `Sequence` | 遅延評価の `Sequence<R>` | `Pair` / `Triple` の `Sequence`。4 個以上は kotlin-tuple の `TupleN` があるときだけ |
| `Iterable` | `List<R>` | 同上を `List` で返す |

```kotlin
import com.example.util.cartesianProduct

// transform で組み合わせを好きな形にする
val labels = cartesianProduct(sequenceOf(1, 2), sequenceOf("a", "b")) { n, s -> "$n$s" }
labels.toList() // [1a, 1b, 2a, 2b]

// transform なしなら Pair / Triple で返る
val pairs: List<Pair<Int, String>> = cartesianProduct(listOf(1, 2), listOf("a"))

// 先頭の Sequence が無限でも遅延評価で取り出せる
cartesianProduct(generateSequence(0) { it + 1 }, sequenceOf("a", "b")) { n, s -> "$n$s" }.take(3)

// kotlin-tuple の Tuple があるモジュールでは 4 個以上も Tuple で返る
val tuples: List<Tuple4<Int, String, Boolean, Char>> =
    cartesianProduct(listOf(1, 2), listOf("a"), listOf(true), listOf('x', 'y'))
```

組み合わせは辞書順に並ぶ (最後の引数がいちばん速く変わる)。

## スキルが置くもの

| ファイル | 中身 |
|---|---|
| `gradle/cartesian-product.gradle.kts` | `generateCartesianProduct` タスクを登録する Gradle script plugin。スキルの [`assets/cartesian-product.gradle.kts`](./kotlin-cartesian-product/assets/cartesian-product.gradle.kts) の写し |
| `<module>/build.gradle.kts` の末尾 | package・最大個数・Tuple の package を設定して script plugin を apply し、生成先を source set に足すブロック |
| `<module>/build/generated/cartesianProduct/kotlin/.../CartesianProduct.kt` | build のたびに生成される。コミットしない |

設定ブロックはマーカーコメントで囲まれている。設定を変えるときは、スキルの setup script を新しい値で実行し直す (同じ値なら何も変わらない)。

## 前提条件・既知の制約

- Kotlin DSL (`build.gradle.kts`) の Kotlin/JVM と Kotlin Multiplatform のモジュールで確かめている。Android だけのモジュールと Groovy DSL には対応していない
- 確かめた版は Gradle 9.9.3・Kotlin 2.5.0 である。configuration cache と `allWarningsAsErrors` を有効にしても通る
- KMP は jvm target でビルド・テストした。生成されるのは `commonMain` の純粋な Kotlin コードである
- `Sequence` を渡すとき、先頭以外の引数は何度も走査される。一度しか走査できない Sequence (`constrainOnce()`) は例外になる
- IDE で補完が効くのは、Gradle の同期のあとに一度ビルドしてからである
- 検証は CI (`.github/workflows/kotlin-cartesian-product-check.yml`) が `scripts/kotlin-cartesian-product/check/` のプロジェクトで回す
