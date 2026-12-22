# kotlin-cartesian-product

[English](./kotlin-cartesian-product.md)

Kotlin / Kotlin Multiplatform のモジュールで、型安全な `cartesianProduct(...)` (直積・全組み合わせ) を使えるようにする Claude Code スキル。
関数は手で書かない。Gradle の script plugin に入ったタスクが、引数 2 個から N 個までの overload を生成する。

## クイックスタート

### 1. スキルをインストール:

```bash
gh skill install tbsten/skills kotlin-cartesian-product
```

### 2. AI エージェントに依頼:

```
shared モジュールで cartesianProduct(sequenceA, sequenceB) みたいな全組み合わせを作る関数を使えるようにして。
```

スキルがモジュールと package を推測してユーザーに確認し、同梱の setup script で Gradle の設定を入れる。

## 使い方

次のような依頼でスキルが発動する。

- 「cartesianProduct を使えるようにして」
- 「複数のリストの全組み合わせを型安全に作りたい」
- 「for のネストで直積を作っているのをやめたい」
- 「tuple と同じ要領で cartesianProduct をアリティ別に生成して」

確認されるのは次の 5 つである。

| 項目 | 既定値 |
|---|---|
| 対象モジュール | プロジェクトから推測 (KMP は `commonMain` に入る) |
| package | モジュールの既存 package から推測 |
| 最大で何個の Sequence / Iterable を受けるか | 6 (2〜20) |
| 生成のタイミング | 手動 (Gradle タスクを叩いたときだけ)。選べば compile のたびの自動生成にもできる |
| Tuple を返す overload (4 個以上) | モジュールに [kotlin-tuple](./kotlin-tuple.ja.md) の Tuple があれば使う |

セットアップ後は次のように書ける。組み合わせは辞書順に並ぶ (最後の引数がいちばん速く変わる)。

```kotlin
import com.example.util.cartesianProduct

// combine で組み合わせを好きな形にする
val labels = cartesianProduct(sequenceOf(1, 2), sequenceOf("a", "b")) { n, s -> "$n$s" }
labels.toList() // [1a, 1b, 2a, 2b]

// combine を渡さなければ Pair / Triple で返る
val pairs: List<Pair<Int, String>> = cartesianProduct(listOf(1, 2), listOf("a"))

// 先頭の Sequence が無限でも遅延評価で取り出せる
cartesianProduct(generateSequence(0) { it + 1 }, sequenceOf("a", "b")) { n, s -> "$n$s" }.take(3)

// kotlin-tuple の Tuple があるモジュールでは 4 個以上も Tuple で返る
val tuples: List<Tuple4<Int, String, Boolean, Char>> =
    cartesianProduct(listOf(1, 2), listOf("a"), listOf(true), listOf('x', 'y'))
```

## 生成される関数

引数 2 個から最大個数までのそれぞれについて、次の overload が生成される。引数名は `sequence1`, `sequence2`, ... (Iterable 版は `iterable1`, ...) で、`combine` ありの版では最後の引数が `combine` である。

| 入力 | `combine` あり | `combine` なし |
|---|---|---|
| `Sequence` | 遅延評価の `Sequence<R>` | `Pair` / `Triple` の `Sequence`。4 個以上は kotlin-tuple の `TupleN` があるときだけ |
| `Iterable` | `List<R>` | `Pair` / `Triple` (4 個以上は `TupleN`) の `List`。条件は `Sequence` と同じ |

<details>
<summary>2 個の Sequence 用に生成されるコード</summary>

```kotlin
/**
 * Returns the cartesian product of [sequence1], [sequence2] as a lazy [Sequence],
 * combining each combination with [combine].
 *
 * Combinations are emitted in lexicographic order: the last argument varies fastest.
 * Each argument except [sequence1] is iterated once per combination of the preceding ones,
 * so it must be re-iterable (a constrained-once sequence throws).
 */
fun <A1, A2, R> cartesianProduct(
    sequence1: Sequence<A1>,
    sequence2: Sequence<A2>,
    combine: (A1, A2) -> R,
): Sequence<R> = sequence {
    for (a1 in sequence1) {
        for (a2 in sequence2) {
            yield(combine(a1, a2))
        }
    }
}

/**
 * Returns the cartesian product of [sequence1], [sequence2] as a lazy [Sequence] of [Pair].
 *
 * See the overload with `combine` for the iteration order.
 */
fun <A1, A2> cartesianProduct(
    sequence1: Sequence<A1>,
    sequence2: Sequence<A2>,
): Sequence<Pair<A1, A2>> = cartesianProduct(sequence1, sequence2) { a1, a2 -> Pair(a1, a2) }
```

</details>

<details>
<summary>3 個の Iterable 用に生成されるコード</summary>

```kotlin
/**
 * Returns the cartesian product of [iterable1], [iterable2], [iterable3] as a [List],
 * combining each combination with [combine].
 *
 * Combinations are emitted in lexicographic order: the last argument varies fastest.
 * Each argument except [iterable1] is iterated once per combination of the preceding ones.
 */
fun <A1, A2, A3, R> cartesianProduct(
    iterable1: Iterable<A1>,
    iterable2: Iterable<A2>,
    iterable3: Iterable<A3>,
    combine: (A1, A2, A3) -> R,
): List<R> = buildList {
    for (a1 in iterable1) {
        for (a2 in iterable2) {
            for (a3 in iterable3) {
                add(combine(a1, a2, a3))
            }
        }
    }
}

/**
 * Returns the cartesian product of [iterable1], [iterable2], [iterable3] as a [List] of [Triple].
 *
 * See the overload with `combine` for the iteration order.
 */
fun <A1, A2, A3> cartesianProduct(
    iterable1: Iterable<A1>,
    iterable2: Iterable<A2>,
    iterable3: Iterable<A3>,
): List<Triple<A1, A2, A3>> = cartesianProduct(iterable1, iterable2, iterable3) { a1, a2, a3 -> Triple(a1, a2, a3) }
```

</details>

<details>
<summary>kotlin-tuple の Tuple があるとき、4 個の Sequence 用に生成される combine なしのコード</summary>

```kotlin
import com.example.tuple.Tuple4

/**
 * Returns the cartesian product of [sequence1], [sequence2], [sequence3], [sequence4] as a lazy [Sequence] of [Tuple4].
 *
 * See the overload with `combine` for the iteration order.
 */
fun <A1, A2, A3, A4> cartesianProduct(
    sequence1: Sequence<A1>,
    sequence2: Sequence<A2>,
    sequence3: Sequence<A3>,
    sequence4: Sequence<A4>,
): Sequence<Tuple4<A1, A2, A3, A4>> = cartesianProduct(sequence1, sequence2, sequence3, sequence4) { a1, a2, a3, a4 -> Tuple4(a1, a2, a3, a4) }
```

</details>

## 生成のタイミング

| | 手動 (既定) | 自動 |
|---|---|---|
| 生成するとき | `./gradlew :<module>:generateCartesianProduct` を叩いたときだけ | compile のたびに (compile の前にタスクが走る) |
| 生成先 | `src/<source set>/kotlin/<package>/CartesianProduct.kt` | `build/generated/cartesianProduct/kotlin/<package>/CartesianProduct.kt` |
| コミット | する | しない |
| 向いている場面 | 生成物をレビューで見たい・ビルドを軽くしたい | 設定を変えるたびにタスクを叩き直す手間を省きたい |

既定を手動にしているのは、生成物が普通のソースとして見え、ビルドの流れに手を入れずに済むからである。
手動のときは、最大個数などの設定を変えたらタスクを叩き直す。

## スキルが置くもの

| ファイル | 中身 |
|---|---|
| `gradle/cartesian-product.gradle.kts` | `generateCartesianProduct` タスクを登録する Gradle script plugin。スキルの [`assets/cartesian-product.gradle.kts`](./kotlin-cartesian-product/assets/cartesian-product.gradle.kts) の写し |
| `<module>/build.gradle.kts` の末尾 | package・最大個数・Tuple の package・生成のタイミングを設定して script plugin を apply するブロック。自動のときは生成先を source set に足す行も入る |
| `CartesianProduct.kt` | 生成物。置き場所は「生成のタイミング」の表のとおり |

設定ブロックはマーカーコメントで囲まれている。設定を変えるときは、スキルの setup script を新しい値で実行し直す (同じ値なら何も変わらない)。

## 前提条件・既知の制約

- Kotlin DSL (`build.gradle.kts`) の Kotlin/JVM と Kotlin Multiplatform のモジュールで確かめている。Android だけのモジュールと Groovy DSL には対応していない
- 確かめた版は Gradle 9.9.3・Kotlin 2.5.0 である。configuration cache と `allWarningsAsErrors` を有効にしても通る
- KMP は jvm target でビルド・テストした。生成されるのは `commonMain` の純粋な Kotlin コードである
- `Sequence` を渡すとき、先頭以外の引数は何度も走査される。一度しか走査できない Sequence (`constrainOnce()`) を先頭以外に渡すと、例外が投げられる
- 自動生成のとき、IDE で補完が効くのは Gradle の同期のあとに一度ビルドしてからである
- 検証は CI ([`.github/workflows/kotlin-cartesian-product-check.yml`](../.github/workflows/kotlin-cartesian-product-check.yml)) が [`scripts/kotlin-cartesian-product/check/`](../scripts/kotlin-cartesian-product/check/) のプロジェクトで回す
