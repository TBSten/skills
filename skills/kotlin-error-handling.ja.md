# kotlin-error-handling

[English](./kotlin-error-handling.md)

Kotlin (Multiplatform / Android / JVM) のエラーハンドリング・ワーニング検知を扱う [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。
基盤のコードと、規約を書いた rule をプロジェクトに入れ、指定した関数の異常系を洗い出してハンドリングを足す。

## インストール

```bash
gh skill install tbsten/skills kotlin-error-handling
```

## 使い方

頼まれた内容から、スキルが 4 つのモードのどれかを選ぶ。

| モード | 頼み方の例 | すること |
|---|---|---|
| setup | 「エラーハンドリングの基盤を入れて」 | 基盤のコードを層ごとに決めた場所へ置き、規約を `.claude/rules/kotlin-error-handling.md` として入れる |
| fix-abnormal-cases | 「`UserRepository.fetch` の異常系を洗い出して対応して」 | 起こりうる異常系を洗い出し、Error / Warning / リトライ / 復帰に振り分けて改修し、テストを足す |
| add-error | 「`AppError` に課金エラーを足して」 | 空いているエラーコードを選んでサブクラスを足し、`toAppError()` とテストもそろえる |
| review | 「このブランチのエラーハンドリングをレビューして」 | script で違反を探し、script で拾えない観点はコードを読んで確かめ、1 指摘 1 行で報告する |

## fix-abnormal-cases の例

「`OrderRepository.fetchOrders` の異常系を洗い出して対応して」と頼んだときの変更の一部を示す。
改修前は、どんな失敗も空のリストになり、画面には「注文が 0 件」と出ていた。キャンセルも握りつぶしていた。

```kotlin
// Before
class OrderRepository(private val api: OrderApi) {
    suspend fun fetchOrders(userId: String): List<Order> = try {
        api.fetchOrders(userId)
    } catch (e: Exception) {
        emptyList()
    }
}

// After
class OrderRepository(
    private val api: OrderApi,
    private val handleWarning: HandleWarning,
) {
    suspend fun fetchOrders(userId: String): List<Order> {
        val orders = suspend { runSuspendCatching { api.fetchOrders(userId) }.getOrElse { throw it.toAppError() } }
            .retryIf { it is AppError && it.shouldAutoRetry }
            .invoke()
        val (valid, broken) = orders.partition { it.id.isNotBlank() && it.total >= 0 }
        if (broken.isNotEmpty()) handleWarning("OrderRepository.fetchOrders: broken orders dropped", "count=${broken.size}")
        return valid
    }
}
```

あわせて、洗い出した異常系の表と、異常系ごとのテストを出す。

| 異常系 | 振り分け | 対応 |
|---|---|---|
| 圏外・タイムアウト・5xx | リトライ → Error | `retryIf` でリトライし、回数が尽きたら `AppError` を投げる。それを ViewModel の `handleError` が受ける |
| 401・パース失敗 | Error | リトライせず `AppError.Unauthorized` / `AppError.DataParse` |
| id が空・合計が負の注文 | Warning | その注文だけ捨てて `handleWarning` に通知し、残りは表示する |
| 画面を離れたときのキャンセル | Error にしない | `runSuspendCatching` が再スローする |

## 規約の要点

1. **AppError** — `sealed class` のエラーモデル。エラーコード体系 (1xxx=ネットワーク, 2xxx=認証, 3xxx=データ, 9xxx=その他) と、一時的な失敗を表す `shouldAutoRetry` を持つ
2. **エラーマッピング** — Data 層の境界で、生の例外を `toAppError()` で `AppError` に 1 回だけ変換する
3. **CancellationException** — 必ず再スローする。suspend 関数の中では `runCatching` の代わりに `runSuspendCatching` を使う
4. **HandleError / HandleWarning** — 操作を続けられない異常は Error、処理は続けられるが検知したい異常は Warning に流す
5. **リトライ・リカバリ** — `suspend () -> R` の拡張関数 (`retryIf` / `retryWithBackoff` / `recover` / `timeout` など) をチェーンで組み合わせる

```kotlin
// 1. AppError: エラーコードと「リトライしてよいか」を持つ sealed class
sealed class AppError(errorCode: String, message: String) : Exception("[$errorCode] $message") {
    open val shouldAutoRetry: Boolean = false

    class Network(message: String) : AppError("1001", message) {
        override val shouldAutoRetry: Boolean = true
    }
    class Unauthorized(message: String) : AppError("2001", message)
    // Timeout / ServerError / NotFound / DataParse / Unknown ...
}

// 2. Data 層の境界で、生の例外を 1 回だけ AppError に変換する
class ItemRepository(private val api: ItemApi) {
    suspend fun fetchItems(): List<Item> =
        runSuspendCatching { api.getItems() } // 3. CancellationException は再スローされる
            .getOrElse { throw it.toAppError() }
}

// 4. ViewModel はユーザー操作ごとに handleError で囲む。続けられる異常は handleWarning へ
class ItemListViewModel(
    private val repository: ItemRepository,
    private val handleError: HandleError,
    private val handleWarning: HandleWarning,
) : ViewModel() {
    fun onRefresh() {
        viewModelScope.launch {
            handleError.invokeSuspend {
                // 5. 一時的な失敗 (圏外・タイムアウト・5xx) だけリトライする
                val items = suspend { repository.fetchItems() }
                    .retryIf { it is AppError && it.shouldAutoRetry }
                    .invoke()
                val (valid, broken) = items.partition { it.price >= 0 }
                if (broken.isNotEmpty()) handleWarning("negative price", "ids=${broken.map { it.id }}")
                _items.value = valid
            }
        }
    }
}
```

規約の本文は [`references/conventions.md`](./kotlin-error-handling/references/conventions.md) にある。setup は、この本文にファイルの配置先の表を足したものを rule として入れる。

## setup で置くファイル

| ファイル | 内容 | 層 |
|---|---|---|
| [`AppError.kt`](./kotlin-error-handling/assets/kotlin/AppError.kt) | エラーモデル | domain |
| [`HandleError.kt`](./kotlin-error-handling/assets/kotlin/HandleError.kt) / [`HandleWarning.kt`](./kotlin-error-handling/assets/kotlin/HandleWarning.kt) | ハンドラの interface | domain |
| [`RunSuspendCatching.kt`](./kotlin-error-handling/assets/kotlin/RunSuspendCatching.kt) | suspend 用の `runCatching` の代わり | common |
| [`SuspendFunctionChain.kt`](./kotlin-error-handling/assets/kotlin/SuspendFunctionChain.kt) | retry など 9 つのユーティリティ | common |
| [`ToAppError.kt`](./kotlin-error-handling/assets/kotlin/ToAppError.kt) | 例外から `AppError` への変換 (Ktor 3 の例) | data |
| [`HandleErrorDefault.kt`](./kotlin-error-handling/assets/kotlin/HandleErrorDefault.kt) | UI 向けの実装 (Compose で観測できるエラー一覧) | ui |
| [`HandleErrorForTest.kt`](./kotlin-error-handling/assets/kotlin/HandleErrorForTest.kt) | テスト用の Fake (Error / Warning) | test |

- 置き場所 (source set と package) は、AI がプロジェクトを見て層ごとに決める。ファイルのコピー、package 名の置き換え、層をまたぐ import の追加は script が行う
- `common` はどの層からも使うユーティリティの置き場所で、共通モジュールが無ければ domain に置く
- 層を分けていないプロジェクトでは、すべて同じ場所に置ける
- HTTP クライアントが例と違うときは、script が残した TODO の箇所だけを AI が書き換える
- DI への登録は DI framework ごとに書き方が大きく違うので、ひな形を同梱しない。AI は、プロジェクトで既に使っている DI の書き方に合わせて `HandleError` と `HandleWarning` を登録する

## 同梱の script

| script | 使うモード | すること |
|---|---|---|
| [`setup.py`](./kotlin-error-handling/scripts/setup.py) | setup | 基盤のコードと rule を置く。2 回目は何も変えず、手で直したファイルは `--force` なしに上書きしない |
| [`check.py`](./kotlin-error-handling/scripts/check.py) | review / fix-abnormal-cases | suspend の中の `runCatching`、`CancellationException` を再スローしない `catch (e: Exception)`、空の catch を探す。差分だけも見られる |
| [`error_codes.py`](./kotlin-error-handling/scripts/error_codes.py) | add-error | `AppError.kt` のエラーコードの一覧と、カテゴリごとの次の空きコードを出す |

## 検証状況

[`scripts/kotlin-error-handling/check/run.sh`](../scripts/kotlin-error-handling/check/run.sh) (CI は [`.github/workflows/kotlin-error-handling-check.yml`](../.github/workflows/kotlin-error-handling-check.yml)) で、次を確かめている。

- setup.py で Kotlin/JVM の 5 モジュール (common・domain・data・ui・testing) に基盤を置き、Kotlin 2.5.0・Ktor 3.6.3・Compose runtime 1.13.1 でコンパイルが通る
- fix-abnormal-cases の流儀 (境界での `toAppError()`・`retryIf`・Warning・`invokeSuspend`) に沿ったコードのテストが通り、キャンセルが Error として扱われない
- check.py の検出結果が fixture の期待どおりになる
- スキルをプロジェクトの `.claude/skills/` に入れた状態でも、setup.py と check.py がスキル同梱の `.kt` を見ない

ほかに、注文一覧の小さなサンプルプロジェクトで、setup と fix-abnormal-cases を AI に手順どおり通しで行わせた。異常系 15 件を洗い出して改修し、足したテスト 15 件が通った。

Android・iOS の実機での動作は確かめていない。

## 以前の rule からの移行

以前の rule [`kmp-error-handling`](../rules/kmp-error-handling.ja.md) (Archived) の内容は、このスキルの setup が入れる rule に引き継いだ。
rule を入れていたプロジェクトは、`.claude/rules/kmp-error-handling.md` と `docs/error-handling/` を消してから setup を実行する。
基盤のコードを既に自分のプロジェクトに置いているときは、setup がそれを見つけて止まる。そのときは、既存の基盤を使い続けるかどうかを選ぶ。
