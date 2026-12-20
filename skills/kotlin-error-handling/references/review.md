# review: エラーハンドリングが規約どおりか見る

## Step 1: 対象を決める

| 指示 | 対象 |
|---|---|
| ファイル・ディレクトリを指定 | そのパス |
| PR・ブランチ・「変更をレビュー」 | ベースブランチとの差分 (BASE = `git merge-base HEAD <ベース>`。ベースが分からなければ `origin/main`) |
| 指定なし | 未コミットの変更があれば `HEAD` を BASE に、無ければベースブランチとの差分 |

差分が対象のときは、足した・変えた行だけを指摘する。

## Step 2: script を実行する

script を読解・書き換え・再実装せず、そのまま実行する。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/check.py <パス...>
python3 ${CLAUDE_SKILL_DIR}/scripts/check.py --diff <BASE> --repo <リポジトリ>
```

- `error` はそのまま違反として扱う。コメント・文字列の解析を誤った明らかな誤検出だけ外す
- `check` は候補。そのラムダがコルーチンの中で動くかを読んで確かめ、動くものだけ残す
- 終了 1 は `error` の違反があるということで、script の失敗ではない
- 最終行 `OK|NG kotlin-error-handling-check: files=…` の `files=0` は対象に `.kt` が無いということ。対象の決め方を見直す
- 終了 2 は使い方の誤りで、stderr の `FIX:` に従う

## Step 3: script で見つからないものを読む

`${CLAUDE_SKILL_DIR}/references/conventions.md` を読み、対象のコードで次を確かめる。

- Data 層の公開関数が生の例外 (IOException など) を外に出していないか。`toAppError()` は境界で 1 回だけか
- ViewModel のユーザー操作が `handleError` / `handleError.invokeSuspend` で囲まれているか
- 例外を投げずに `null` や空を返して異常を隠していないか。隠すなら `HandleWarning` に通知しているか
- 書き込み系の操作をリトライしていないか
- `AppError` に新しい種類を足したのに、コードの重複・`toAppError()` の分岐漏れが無いか
- 異常系のテストに `HandleErrorForTest` / `HandleWarningForTest` を使っているか

## Step 4: 報告する

ファイルごとに 1 指摘 1 行の表で報告する。

```markdown
## path/to/UserRepository.kt

| 行 | ルール | 指摘 | 直し方 |
|---|---|---|---|
| 42 | swallow-cancellation | `catch (e: Exception)` がキャンセルを握りつぶす | `runSuspendCatching { }.getOrElse { throw it.toAppError() }` |
```

- Step 3 で見つけたものは、ルール欄に conventions.md の節番号 (例: `§2`) を書く
- 指摘が無ければ「違反なし」と、見た範囲 (ファイル数・BASE) を書く
- ユーザーが直すことを求めたときだけ直す。直したら Step 2 を再実行して終了 0 (`errors=0`) を確かめる
