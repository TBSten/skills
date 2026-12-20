# kotlin-tuple check

kotlin-tuple skill の `scripts/setup.py` と `assets/kotlin-tuple.gradle.kts` を、実際の Gradle ビルドで確かめる。

```bash
scripts/kotlin-tuple/check/run.sh          # 作業用ディレクトリは終わったら消す
scripts/kotlin-tuple/check/run.sh --keep   # 生成物を見たいとき
```

このディレクトリを一時ディレクトリに写し、setup.py をかけてからテストを回す。ここにあるモジュールの build.gradle.kts には setup.py の設定ブロックを書かない。

| モジュール | 種類 | 確かめること |
|---|---|---|
| `jvm` | Kotlin/JVM・手動生成 | package `com.example.tuple`・N = 20・全部入りの生成物が skill の `example/` と 1 バイトも違わない。serializer・awaitAll・awaitAllCatching・allNotNullOrNull・TupleResult が動く |
| `kmp` | Kotlin Multiplatform (jvm)・自動生成 | 選んだ部品 (tuple・factory・allnotnull・result) だけが `build/generated` に出て、`commonTest` から使える |

ほかに見ること:

- setup.py の preflight: 生成先の外に Tuple があれば終了 3、生成先に既にファイルがあれば終了 2 (`--force` で通る)
- setup.py の 2 回目が何もファイルを変えない (冪等)
- 手動生成では test が `generateTuple` を呼ばず、自動生成では呼ぶ
- 2 回目のビルドで configuration cache が再利用される
- `allWarningsAsErrors = true` で生成コードに警告が出ない

生成コードを変えるときは `assets/kotlin-tuple.gradle.kts` と `example/` を一緒に直す。CI は `.github/workflows/kotlin-tuple-check.yml`。
