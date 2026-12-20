エラーハンドリング・ワーニング検知に関連するコードを書く・変える際は、以下の規約に従うこと。

**基盤のコードをゼロから書かないこと。** `AppError` / `HandleError` などの実装は setup 済みで、下の「配置先」にある。
異常系の洗い出しと改修・エラー種別の追加・規約のレビューは kotlin-error-handling skill の各モードで行う。

## 1. AppError — sealed class によるエラーモデル

- アプリ全体で使うエラーは `sealed class AppError` で定義する
- エラーコード体系で分類する (1xxx=ネットワーク・通信, 2xxx=認証・認可, 3xxx=データ, 9xxx=その他)
- `shouldAutoRetry` プロパティで一時的エラー (Network, Timeout, ServerError) を識別する
- `Exception` を継承し、エラーコードとメッセージを `"[$errorCode] $message"` 形式で保持する
- 新しいエラーを追加する際は既存のコード体系に従い、適切なカテゴリに配置する

## 2. エラーマッピング — Data 層で AppError に変換

- Data 層の HTTP クライアント等で発生する例外は `Throwable.toAppError()` 拡張関数で
  `when` 分岐により統一的に `AppError` に変換する。Data 層より上に生の例外 (IOException 等) を出さない
- 変換は Data 層の境界 (Repository / DataSource の公開関数) で 1 回だけ行う:

  ```kotlin
  suspend fun fetchUser(id: UserId): User =
      runSuspendCatching { api.getUser(id) }
          .getOrElse { throw it.toAppError() }
  ```

- HTTP ステータスコード → 対応する `AppError` サブクラス
  (401=Unauthorized, 404=NotFound, 5xx=ServerError, その他=Unknown.Api)
- リクエストタイムアウト → `AppError.Timeout` / `IOException` → `AppError.Network` /
  `SerializationException` → `AppError.DataParse`
- 既に `AppError` の場合はそのまま返し、未知の例外は `AppError.Unknown` にフォールバックする

## 3. CancellationException の扱い — 必ず再スロー

- suspend 関数内で例外をキャッチする際は、`CancellationException` を **絶対に握りつぶさない**
- `runCatching` を suspend 関数内で直接使わない。代わりに `runSuspendCatching` を使う
  (`CancellationException` をキャッチせず再スローする)
- `catch (e: Exception)` / `catch (e: Throwable)` を suspend の文脈で書くときは、手前に
  `catch (e: CancellationException) { throw e }` を置く
- retry / recover 等のユーティリティも全て `CancellationException` を即座に伝播させる
- 空の catch で例外を捨てない。捨てて良い理由があるならコメントで書き、検知はしたいなら `HandleWarning` に流す

## 4. HandleError / HandleWarning — エラー・警告のハンドリング戦略

- `HandleError`: エラーハンドリングを抽象化する interface。`handle(exception)` で処理、
  `invoke { ... }` で同期ブロック、`invokeSuspend { ... }` で suspend ブロック
  (`runSuspendCatching` 使用) のエラーを自動キャッチ、`plus` 演算子で複数ハンドラを合成できる
- `HandleWarning`: 警告を文字列ベースで通知する interface。エラーとは別に管理する
- 使い分け:

  | 状況 | 使うもの |
  |---|---|
  | 操作を続けられない・ユーザーに知らせる必要がある | 例外 (`AppError`) を投げ、`HandleError` で受ける |
  | 処理は続けられる (既定値で補える・該当要素を捨てられる) が、起きたことは検知したい | `HandleWarning` に通知して処理を続ける |
  | 一時的な失敗 (`shouldAutoRetry`) | `retryIf { it is AppError && it.shouldAutoRetry }` などでリトライし、尽きたら Error |
  | 失敗しても代わりの値で正しく動ける (キャッシュ・空リストなど) | `recover` で復帰する。黙って捨てたくないなら `HandleWarning` も併用 |

- 層の責務: Domain=interface 定義 / UI=`HandleErrorDefault` (`mutableStateListOf` でエラーを
  保持し UI に通知) / Data=`CrashlyticsHandleError` 等の外部サービス報告 /
  App=使っている DI の慣習に従って `HandleError` / `HandleWarning` を provide し、複数の実装は `plus` で合成する
- ViewModel では `handleError` を DI で受け取り、ユーザー操作ごとに囲む:

  ```kotlin
  fun onRefreshClick() {
      viewModelScope.launch {
          handleError.invokeSuspend {
              _uiState.value = repository.fetchItems().toUiState()
          }
      }
  }
  ```

- テストでは Fake 実装 (`HandleErrorForTest` / `HandleWarningForTest`) を使い、
  エラー・警告が正しく処理されたか検証する

## 5. リトライ・リカバリユーティリティ — 関数型チェーン

- `runSuspendCatching` とこれらのユーティリティは、どの層からも使う共通モジュール (`core/common` など) に置き、`suspend () -> R` の拡張関数としてメソッドチェーンで組み合わせる
- リトライ・復帰は UseCase で書く。UseCase が無ければ Repository で、`toAppError()` で変換した後に書く
- 全てのユーティリティは `CancellationException` を即座に再スローし、
  リトライ前に `yield()` でコルーチンに協調的にスケジューラを譲る
- 提供するユーティリティ (`SuspendFunctionChain.kt`):
  `retry(maxRetryCount)` / `retryIf(predicate)` /
  `retryWithBackoff(maxRetryCount, initialDelay, maxDelay, factor)` / `recover(transform)` /
  `onSuccess(action)` / `onError(action)` / `timeout(duration)` / `measure(onMeasured)` /
  `minimumDelay(duration)`
- `timeout` が投げる `TimeoutCancellationException` は `CancellationException` なので、後段の `recover` / `onError` では捕まらない。
  タイムアウトを扱いたいときはチェーンの外で `AppError.Timeout` に変換する

```kotlin
suspend { api.fetchData() }
    .retryIf { it is AppError && it.shouldAutoRetry }
    .timeout(30.seconds)
    .onError { logger.error(it) }
    .invoke()
```
