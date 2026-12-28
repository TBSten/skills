---
id: invoke-on-completion-callbacks
tags: [general]
category: errors
detect: script
summary: invokeOnCompletion で成功・キャンセル・失敗を分けるときは、ラムダの中で分岐せず onSuccess / onCancel / onFailure を名前付き引数で渡す
---

# invoke-on-completion-callbacks

- `Job.invokeOnCompletion { cause -> if (cause == null) ... else ... }` のように、受け取った `cause` で分岐しない。どの枝が何の時に走るかが読み取りにくく、キャンセルを失敗として扱う不具合になりやすい
- 代わりに、プロジェクトに 1 つ置いた拡張 `invokeOnCompletion(onSuccess = …, onCancel = …, onFailure = …)` を名前付き引数で呼ぶ
- `cause` は 3 通りある: `null` (正常に完了)、`CancellationException` (キャンセル。`viewModelScope` の破棄や画面を閉じたときもこれ)、それ以外 (例外で失敗)。キャンセルを `onFailure` に入れると、画面を閉じただけでエラー表示やエラーログが出る
- 何もしない枝は `{ /* 理由 */ }` と明示する (`no-callback-default`・`empty-lambda-reason`)。拡張のコールバックにデフォルト値は付けない
- 成否に関係なく同じ後片付けをするだけ (`cause` を見ない) なら、元の `invokeOnCompletion { }` のままでよい
- 同じコルーチンの中で続きを書けるなら、`invokeOnCompletion` を使わず `launch { }` の中で `try` / `catch` / `finally` に書く。`invokeOnCompletion` は、外から渡された `Job` の終わりを待つときに使う
- ハンドラは Job を終わらせたスレッドで同期的に呼ばれる。重い処理・ブロックする処理・UI スレッド前提の処理を直接書かず、例外を投げない (投げると `CompletionHandlerException` に包まれて例外ハンドラに渡る)
- script は、ラムダの引数 (`it` を含む) を `== null` / `!= null` / `is` / `when (…)` で調べている `invokeOnCompletion { }` を違反として出す。`fun …invokeOnCompletion(` を宣言しているファイル (拡張そのもの) は対象外

```kotlin
// 🆖
launch {
    sync()
}.invokeOnCompletion { exception ->
    if (exception == null) {
        showDone()
    } else {
        showError(exception)
    }
}

// 🆗
launch {
    sync()
}.invokeOnCompletion(
    onSuccess = { showDone() },
    onCancel = { /* 画面を閉じただけなので何も出さない */ },
    onFailure = { showError(it) },
)
```

プロジェクトに拡張が無ければ、共通のモジュール (無ければ使う側のモジュール) の `JobExt.kt` に置く。

```kotlin
import kotlin.coroutines.cancellation.CancellationException
import kotlinx.coroutines.DisposableHandle
import kotlinx.coroutines.Job

fun Job.invokeOnCompletion(
    onSuccess: () -> Unit,
    onCancel: (CancellationException) -> Unit,
    onFailure: (Throwable) -> Unit,
): DisposableHandle = invokeOnCompletion { cause ->
    if (cause == null) {
        onSuccess()
    } else if (cause is CancellationException) {
        onCancel(cause)
    } else {
        onFailure(cause)
    }
}
```
