# kotlin-error-handling check

kotlin-error-handling skill の `scripts/` (setup.py・check.py・error_codes.py) を、実際の Gradle ビルドで確かめる。

```bash
scripts/kotlin-error-handling/check/run.sh          # 作業用ディレクトリは終わったら消す
scripts/kotlin-error-handling/check/run.sh --keep   # 置かれたファイルを見たいとき
```

このディレクトリを一時ディレクトリに写し、setup.py で基盤を置いてからビルド・テストを回す。ここにあるモジュールには基盤のファイルを置かない (置くのは setup.py)。

| モジュール | 置かれるもの | 確かめること |
|---|---|---|
| `common` | runSuspendCatching・SuspendFunctionChain | コンパイルできる |
| `domain` | AppError・HandleError・HandleWarning | 別 package (common) の runSuspendCatching を import してコンパイルできる |
| `data` | ToAppError (Ktor 3) | 別 package の AppError を import してコンパイルできる |
| `ui` | HandleErrorDefault (Compose runtime) | 別 package の HandleError を import してコンパイルできる |
| `testing` | HandleErrorForTest・HandleWarningForTest | feature のテストから使える |
| `feature` | (手書きの例) | fix-abnormal-cases の書き方 (境界での toAppError・retryIf・Warning・invokeSuspend) のテストが通る。キャンセルを Error として扱わない |

ほかに見ること:

- setup.py: `--dry-run` は何も書かない、2 回目は何も変えない (冪等)、内容の違うファイルがあれば終了 2 (`--force` で通る)、置き場所の外に基盤の型があれば終了 3、rule の `paths:` と配置先の表
- check.py: `fixtures/Violations.kt` の検出結果が `fixtures/Violations.expected` と一致し、置いた基盤と feature には違反が出ない
- error_codes.py: 3xxx の次のコードが 3003
- `allWarningsAsErrors = true` で警告が出ない

DI への登録は DI framework ごとに書き方が違うため、skill は同梱せず AI が慣習に従って書く。ここでは確かめない。CI は `.github/workflows/kotlin-error-handling-check.yml`。
