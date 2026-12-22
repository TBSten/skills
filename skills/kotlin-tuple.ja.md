# Kotlin Tuple Skill

[English](./kotlin-tuple.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin / Kotlin Multiplatform プロジェクトに型安全な Tuple ユーティリティを生成する [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。
`tupleOf()` や、要素ごとの型を保つ `awaitAll()` などを、Gradle のタスクで生成する。

## インストール

```bash
gh skill install tbsten/skills kotlin-tuple
```

## 使い方

AI エージェントに次のように頼む。

```
このプロジェクトに型安全な Tuple ユーティリティをデフォルト設定で追加して。
```

ほかに、次のような頼み方でもスキルが動く。

- 「型安全な awaitAll が欲しい」
- 「並列処理の一部が失敗しても他を巻き込まないようにしたい」
- 「nullable な値をまとめて non-null チェックしたい」

## 何が起きるか

スキルはプロジェクトの構造を見たうえで、Tuple の最大サイズ (N)・生成先モジュール・生成するオプションファイル・生成のタイミングを対話で確認する。
コードは手で書かない。スキルが Gradle の script plugin を置き、その `generateTuple` タスクがコードを生成する。

```kotlin
import com.example.tuple.*

// tupleOf() で Tuple を作り、分解宣言で受け取る
val (id, label, enabled) = tupleOf(1, "a", true)

// kotlinx.coroutines.awaitAll と違い、各要素の型を保つ
coroutineScope {
    val (name, age, active) = awaitAll(
        async { fetchName() },    // Deferred<String>
        async { fetchAge() },     // Deferred<Int>
        async { fetchActive() },  // Deferred<Boolean>
    )
}
```

### 生成されるファイル

最大 8 ファイルを生成する。各ファイルのリンク先は、生成物の例である。

| ファイル | 内容 | 必須 |
|---|---|---|
| [`Tuple.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/Tuple.kt) | Tuple0〜TupleN のデータクラス定義 | 必須 |
| [`TupleFactory.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleFactory.kt) | `tupleOf()` ファクトリ関数 (0〜N 引数) | 必須 |
| [`TupleToList.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleToList.kt) | `toList()` 拡張関数 | 選択 |
| [`AbstractTupleSerializer.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AbstractTupleSerializer.kt) + [`TupleSerializer.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleSerializer.kt) | kotlinx.serialization 用 `KSerializer` 実装。`Tuple2` (= `Pair`) と `Tuple3` (= `Triple`) は組み込みがあるので作らない | 選択 |
| [`AwaitAll.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AwaitAll.kt) | 型安全な `awaitAll()` (Deferred 1〜N 個) | 選択 |
| [`AwaitAllCatching.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AwaitAllCatching.kt) | `Result` の Tuple を返す `awaitAllCatching()`。一部が失敗しても他は巻き込まれない | 選択 |
| [`TupleResult.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleResult.kt) | `Result` の Tuple 用 `allSuccessOrNull()` / `allSuccessOrFailure()` | 選択 |
| [`AllNotNullOrNull.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AllNotNullOrNull.kt) | 全要素が non-null なら Tuple、1 つでも null なら `null` を返す `allNotNullOrNull()` | 選択 |

### 生成のタイミング

| | 手動 (既定) | 自動 |
|---|---|---|
| 生成するとき | `./gradlew :<module>:generateTuple` を叩いたときだけ | compile のたびに (compile の前にタスクが走る) |
| 生成先 | `src/<source set>/kotlin/<package>/` | `build/generated/kotlinTuple/kotlin/<package>/` |
| コミット | する | しない |
| 向いている場面 | 生成物をレビューで見たい・ビルドを軽くしたい | 設定を変えたら叩き直す手間を省きたい |

既定を手動にしているのは、生成物が普通のソースとして見え、ビルドの流れに手を入れずに済むからである。
手動のときは、最大サイズや部品などの設定を変えたらタスクを実行し直す。

スキルがプロジェクトに置くのは次の 2 つである。

- `gradle/kotlin-tuple.gradle.kts` — `generateTuple` タスクを登録する Gradle script plugin ([`assets/kotlin-tuple.gradle.kts`](./kotlin-tuple/assets/kotlin-tuple.gradle.kts) の写し)
- `<module>/build.gradle.kts` の末尾 — package・最大サイズ・部品・生成のタイミングを設定して script plugin を apply するブロック。スキルの setup script を実行し直すと書き換わる

## 前提・制約

- 対応するのは、Kotlin DSL で書いた Kotlin/JVM と Kotlin Multiplatform のモジュール。Gradle 9.9.3・Kotlin 2.5.0 (configuration cache 有効) で確かめている
- Android 専用のモジュールと Groovy DSL には対応していない
