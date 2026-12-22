# Kotlin Tuple Skill

[English](./kotlin-tuple.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin / Kotlin Multiplatform プロジェクトに型安全な Tuple ユーティリティを生成する [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。

## クイックスタート

### 1. スキルをインストール:

```bash
gh skill install tbsten/skills kotlin-tuple
```

### 2. AI エージェントに依頼:

```
このプロジェクトに型安全な Tuple ユーティリティをデフォルト設定で追加して。
```

これだけで、スキルがプロジェクト構造を検出し、設定を確認した上で Tuple ファイルを生成する。

## 機能

最大 8 ファイルを自動生成する。

| ファイル | 内容 | 必須 |
|---|---|---|
| [`Tuple.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/Tuple.kt) | Tuple0〜TupleN のデータクラス定義 | 必須 |
| [`TupleFactory.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleFactory.kt) | `tupleOf()` ファクトリ関数 (0〜N 引数) | 必須 |
| [`TupleToList.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleToList.kt) | `toList()` 拡張関数 | 選択 |
| [`AbstractTupleSerializer.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AbstractTupleSerializer.kt) + [`TupleSerializer.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleSerializer.kt) | kotlinx.serialization 用 `KSerializer` 実装 | 選択 |
| [`AwaitAll.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AwaitAll.kt) | 型安全な `awaitAll()` (Deferred 1〜N 個) | 選択 |
| [`AwaitAllCatching.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AwaitAllCatching.kt) | `Result` の Tuple を返す `awaitAllCatching()`。一部が失敗しても他は巻き込まれない | 選択 |
| [`TupleResult.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleResult.kt) | `Result` の Tuple 用 `allSuccessOrNull()` / `allSuccessOrFailure()` | 選択 |
| [`AllNotNullOrNull.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AllNotNullOrNull.kt) | `allNotNullOrNull()` トップレベル関数 + 拡張関数 | 選択 |

スキルは生成の前に、Tuple の最大サイズ (N)・生成先モジュール・生成するオプションファイル・生成のタイミングを対話で確認する。
コードは手で書かない。スキルが Gradle の script plugin を置き、その `generateTuple` タスクがコードを生成する。

## 使い方

スキルをインストール後、Claude Code に以下のようなリクエストをすると自動的にスキルが発動する。

- 「Tuple を追加して」
- 「tupleOf を生成して」
- 「型安全な awaitAll が欲しい」
- 「複数の Deferred を型安全に await したい」
- 「並列処理の一部が失敗しても他を巻き込まないようにしたい」
- 「awaitAll の結果を Result で受け取りたい」
- 「nullable な値をまとめて non-null チェックしたい」

パッケージ名と出力先ディレクトリは、プロジェクト構造から推測するか、ユーザーに確認して決める。

### Tuple データクラスと `tupleOf()`

```kotlin
import com.example.tuple.*

// tupleOf() でタプルを生成
val empty = tupleOf()                          // Tuple0
val single = tupleOf(42)                       // Tuple1<Int>
val pair = tupleOf("hello", 3.14)              // Tuple2<String, Double> (= Pair)
val triple = tupleOf(1, "a", true)             // Tuple3<Int, String, Boolean> (= Triple)
val quad = tupleOf(1, "a", true, 3.14)         // Tuple4<Int, String, Boolean, Double>

// 分解宣言
val (name, age, active) = tupleOf("Alice", 30, true)

// プロパティ名でアクセス
val t = tupleOf("x", 1, false, 2.0)
println(t.first)   // "x"
println(t.second)  // 1
println(t.fourth)  // 2.0
```

### `toList()`

```kotlin
import com.example.tuple.*

val list: List<Int> = tupleOf(1, 2, 3).toList()          // [1, 2, 3]
val mixed: List<Any> = tupleOf(1, "a", true).toList()    // [1, "a", true]
```

返り値の型は `List<Base>` で、`Base` は全要素の共通スーパータイプ。

### `KSerializer` (kotlinx.serialization)

```kotlin
import com.example.tuple.*
import kotlinx.serialization.json.Json

// Tuple4 は JSON 配列としてシリアライズ: [1, "hello", true, 3.14]
val serializer = Tuple4Serializer(
    Int.serializer(),
    String.serializer(),
    Boolean.serializer(),
    Double.serializer(),
)
val json = Json.encodeToString(serializer, tupleOf(1, "hello", true, 3.14))
// json: [1,"hello",true,3.14]

val decoded = Json.decodeFromString(serializer, json)
// decoded: (1, hello, true, 3.14)
```

> **Note**: `Tuple2` (= `Pair`) と `Tuple3` (= `Triple`) は kotlinx.serialization に組み込みのシリアライザがあるため、カスタムシリアライザは提供されない。

### `awaitAll()` (型安全)

```kotlin
import com.example.tuple.*
import kotlinx.coroutines.*

coroutineScope {
    val (name, age, active) = awaitAll(
        async { fetchName() },    // Deferred<String>
        async { fetchAge() },     // Deferred<Int>
        async { fetchActive() },  // Deferred<Boolean>
    )
    // name: String, age: Int, active: Boolean
}
```

`kotlinx.coroutines.awaitAll` は `List<T>` (共通型が必要) を返すが、このオーバーロードは Tuple を返すことで各要素の型を保持する。

各オーバーロードには Tuple レシーバ形式もある。

```kotlin
coroutineScope {
    val (name, age, active) = tupleOf(
        async { fetchName() },
        async { fetchAge() },
        async { fetchActive() },
    ).awaitAll()
}
```

### `awaitAllCatching()` (一部の失敗を切り離す)

```kotlin
import com.example.tuple.*

val (name, age) = awaitAllCatching(
    { fetchName() },  // Result<String>
    { fetchAge() },   // Result<Int>
)
name.onFailure { log(it) }
val resolvedAge = age.getOrDefault(0)
```

`awaitAll` は fail-fast。1 つの `Deferred` が失敗すると構造化並行性により周囲のスコープごと
キャンセルされ、例外が再送出される。`awaitAllCatching` は `Deferred` ではなく `suspend () -> T` ブロックを
受け取り、コルーチンを自分で起動する。そのため各結果は個別の `Result` に格納され、失敗した
ブロックが他を巻き込むことはない。`CancellationException` は常に再送出されるため、周囲の
コルーチンのキャンセルは従来どおり機能する。

Tuple レシーバ形式では `suspend {}` リテラルが必要。`tupleOf` に素の `{ ... }` を渡すと
非 suspend の関数型として推論されてしまうため。

```kotlin
val (name, age) = tupleOf(
    suspend { fetchName() },
    suspend { fetchAge() },
).awaitAllCatching()
```

### `allSuccessOrNull()` / `allSuccessOrFailure()`

```kotlin
import com.example.tuple.*

val results = awaitAllCatching({ fetchName() }, { fetchAge() })

val values: Tuple2<String, Int>? = results.allSuccessOrNull()
val single: Result<Tuple2<String, Int>> = results.allSuccessOrFailure()  // 最初の失敗を返す
```

`allSuccessOrNull()` は `allNotNullOrNull()` の `Result` 版。`getOrNull()` と違い、成功値としての
`null` は保持される。Tuple 全体が `null` になるのは、`Result.isFailure` の要素があるときだけである。

### `allNotNullOrNull()`

```kotlin
import com.example.tuple.*

val name: String? = "Alice"
val age: Int? = 30

// トップレベル関数
val result: Tuple2<String, Int>? = allNotNullOrNull(name, age)
// result: ("Alice", 30)

// nullable な Tuple の拡張関数
val result2: Tuple2<String, Int>? = tupleOf(name, age).allNotNullOrNull()

// いずれかの要素が null の場合
val missing: Tuple2<String, Int>? = allNotNullOrNull("Alice", null)
// missing: null
```

全要素が non-null なら non-nullable な Tuple を返し、いずれかが null なら `null` を返す。

## 生成のタイミング

| | 手動 (既定) | 自動 |
|---|---|---|
| 生成するとき | `./gradlew :<module>:generateTuple` を叩いたときだけ | compile のたびに (compile の前にタスクが走る) |
| 生成先 | `src/<source set>/kotlin/<package>/` | `build/generated/kotlinTuple/kotlin/<package>/` |
| コミット | する | しない |
| 向いている場面 | 生成物をレビューで見たい・ビルドを軽くしたい | 設定を変えたら叩き直す手間を省きたい |

既定を手動にしているのは、生成物が普通のソースとして見え、ビルドの流れに手を入れずに済むからである。
手動のときは、最大サイズや部品などの設定を変えたらタスクを実行し直す。

スキルが置くのは次の 2 つである。2 つ目の設定ブロックは、スキルの setup script を実行し直すと書き換わる。

- `gradle/kotlin-tuple.gradle.kts` — `generateTuple` タスクを登録する Gradle script plugin ([`assets/kotlin-tuple.gradle.kts`](./kotlin-tuple/assets/kotlin-tuple.gradle.kts) の写し)
- `<module>/build.gradle.kts` の末尾 — package・最大サイズ・部品・生成のタイミングを設定して script plugin を apply するブロック

動作は、Kotlin DSL で書いた Kotlin/JVM と Kotlin Multiplatform のモジュール (Gradle 9.9.3・Kotlin 2.5.0、configuration cache 有効) で確かめている。Android 専用のモジュールと Groovy DSL には対応していない。
生成物が [`example/`](./kotlin-tuple/example/) と 1 バイトも違わないことは CI ([`.github/workflows/kotlin-tuple-check.yml`](../.github/workflows/kotlin-tuple-check.yml)) が確かめる。

## リポジトリ

このスキルは [TBSten/skills](https://github.com/TBSten/skills) の一部。

```
skills/kotlin-tuple/
└── SKILL.md          ← `gh skill install` でインストールされるのはこのディレクトリのみ
```

`kotlin-tuple.md` など、リポジトリ側にだけあるファイルは、スキルをインストールしても入らない。
