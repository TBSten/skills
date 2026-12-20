# fix-abnormal-cases: 異常系を洗い出してハンドリングを足す

指定された関数・クラス・画面 (以下「対象」) で起こりうる異常系を洗い出し、Error / Warning / リトライ / 復帰に振り分けて、規約どおりのハンドリングに改修する。

## Step 1: 前提を確かめる

1. 規約を読む。`.claude/rules/kotlin-error-handling.md` が既に読み込まれていればそれでよく、無ければ `${CLAUDE_SKILL_DIR}/references/conventions.md` を読む (振り分けの基準と各層の書き方)
2. プロジェクトに `AppError` / `HandleError` / `HandleWarning` / `runSuspendCatching` があるか探す。無ければ改修を始めず、setup モード (`references/setup.md`) を先に行うかユーザーに聞く
3. 対象をはっきりさせる。「この画面」「この機能」のように広いときは、関わる ViewModel・UseCase・Repository の公開関数を列挙して対象にする

## Step 2: 既存の違反を拾う

script を読解・書き換え・再実装せず、そのまま実行する。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/check.py <対象のファイル...>
```

終了 1 は `error` の違反があるということで、script の失敗ではない。出た違反 (suspend 内の `runCatching`・`CancellationException` の握りつぶし・空の catch) は、この後の改修でまとめて直す。`check` の指摘は、そのラムダが本当にコルーチンで動くかを読んで確かめる。

## Step 3: 異常系を洗い出す

対象から呼び出し先を Data 層の端 (API・DB・ファイル・プラットフォーム API) まで辿り、呼び出し元 (ViewModel・UI) まで遡る。
下の観点ごとに「対象で起こりうるか」を判断し、起こりうるものを 1 行ずつ書き出す。起こり得ないと判断したものは理由を 1 行で残す。

| 観点 | 例 |
|---|---|
| 通信 | 圏外・切断 (`Network`)、タイムアウト (`Timeout`)、5xx (`ServerError`)、想定外のステータス (`Unknown.Api`) |
| 認証・認可 | 401・トークン切れ (`Unauthorized`)、権限不足 |
| データ | 見つからない (`NotFound`)、パース失敗 (`DataParse`)、空・null・想定外の値・範囲外、件数 0 |
| 入力 | ユーザーが入力した値の不正 (空文字・長すぎ・形式違い) |
| 呼び出し側の前提違反 | 画面遷移の引数や関数の引数が、呼び出し側のバグでしか起こらない値 (空の ID など) |
| 端末・プラットフォーム | ストレージ不足・ファイルが無い、OS の権限拒否、端末に機能が無い |
| 並行性・ライフサイクル | 連打・二重実行、画面を離れたあとの完了 (キャンセル)、古い結果が新しい結果を上書きする |
| 状態の矛盾 | 前提の状態になっていない (ログインしていない・選択が無い)、キャッシュとサーバーの食い違い |

## Step 4: 振り分ける

各異常系を 1 つに振り分ける。迷ったら下の順に当てはめ、最初に当てはまったものにする。

| 振り分け | 当てはまる条件 | 書き方 |
|---|---|---|
| 不要 | 型や前段の検証で起こり得ない | 何も足さない (理由を報告に書く) |
| リトライ | 一時的な失敗 (`shouldAutoRetry` が true) で、繰り返しても副作用が無い | `retryIf { it is AppError && it.shouldAutoRetry }` / `retryWithBackoff`。尽きたら Error へ |
| 復帰 | 代わりの値 (キャッシュ・空リスト・既定値) で、ユーザーに見せる結果として正しい | `recover { ... }`。異常だった事実を残したいなら `HandleWarning` も呼ぶ |
| Warning | 処理は続けられるが、起きたことは開発者が知りたい (要素の一部が壊れている・想定外の値を既定値で補った) | `handleWarning("何が・どこで・値")` を呼んで続ける |
| Error | 操作を続けられない、またはユーザーに知らせる必要がある | Data 層で `AppError` に変換して投げ、ViewModel で `handleError.invokeSuspend { }` で受ける。合う種類が無ければ add-error モード (`references/add-error.md`) で足す |

- 呼び出し側の前提違反は、ユーザーには直せないので、安全に何もしないうえで Warning にする (処理を続けると壊れるなら Error)
- 書き込み系 (送信・決済・削除) は、二重実行になりうるのでリトライに振り分けない (冪等と分かっている場合だけ)
- 仕様が決まっていない振る舞い (復帰するときの代わりの値・ユーザーに見せる文言) は、勝手に決めず仮置きにし、報告で確認事項として挙げる

## Step 5: 改修する

層ごとに conventions.md の書き方で直す。

- Data 層: 公開関数の境界で `runSuspendCatching { ... }.getOrElse { throw it.toAppError() }`。生の例外を上に出さない
- Domain 層 (UseCase など): リトライ・復帰・Warning をユーティリティのチェーンで書く。`HandleWarning` はコンストラクタで受け取る
- UseCase が無いプロジェクトでは、リトライ・復帰・Warning を Repository に書く (`toAppError()` で変換した後にリトライする)。このためだけに UseCase を作らない
- ViewModel: ユーザー操作ごとに `handleError.invokeSuspend { }` (同期処理は `handleError { }`) で囲む。二重実行は実行中フラグや `Job` で防ぐ
- 入力の検証: 入力エラーは UI の状態 (エラーメッセージ) として返す。例外にしない

## Step 6: テストを足す

振り分けた異常系ごとに 1 つ以上テストを足す。プロジェクトのテストの書き方 (フレームワーク・置き場所) に合わせる。

- 依存を Fake にして異常を起こす (例外を投げる・空を返す)。Data 層より上のテストでは、Fake から `AppError` を直接投げてよい。`toAppError()` の変換 (HTTP ステータス・例外型) は Data 層のテストで確かめ、Ktor なら `ktor-client-mock` が依存にあれば使う
- コルーチンは `runTest` で動かす。ViewModel に `this` (TestScope) を渡し、操作が返す `Job` を `join()` すると待てる。`backgroundScope` を渡したときは `advanceUntilIdle()` では進まないので `runCurrent()` を使う
- 例外を期待するテストは `runCatching` ではなく `assertFailsWith` / `shouldThrow` で書く (suspend の中の `runCatching` は check.py に指摘される)
- テスト名はプロジェクトの既存のテストの付け方に合わせる (バッククォートの日本語名が使えない環境もある)
- Error は `HandleErrorForTest.errors` に期待した `AppError` が入ること、Warning は `HandleWarningForTest.warnings` に通知が入ることを確かめる
- リトライは呼ばれた回数、復帰は返った値を確かめる
- キャンセルしたときに `CancellationException` が伝わること (Error として扱われないこと) を、少なくとも 1 つ確かめる

## Step 7: 確かめて報告する

1. Step 2 の script をもう一度実行し、終了 0 (`errors=0`) になったことを確かめる (残した `check` は理由を報告に書く)
2. プロジェクトのビルドと、足したテストを実行する
3. 次の表で報告する。最後に、仮置きにした仕様 (Step 4) を確認事項として並べる

```markdown
| 異常系 | 発生源 | 振り分け | 対応 | テスト |
|---|---|---|---|---|
| 圏外で取得できない | UserRepository.fetch | リトライ → Error | retryIf + AppError.Network | UserViewModelTest "圏外なら…" |
```
