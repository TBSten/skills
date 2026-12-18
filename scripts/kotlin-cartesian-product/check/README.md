# kotlin-cartesian-product check

kotlin-cartesian-product skill の `scripts/setup.py` と `assets/cartesian-product.gradle.kts` を、実際の Gradle ビルドで確かめる。

```bash
scripts/kotlin-cartesian-product/check/run.sh          # 作業用ディレクトリは終わったら消す
scripts/kotlin-cartesian-product/check/run.sh --keep   # 生成物を見たいとき
```

このディレクトリを一時ディレクトリに写し、setup.py をかけてからテストを回す。ここにあるモジュールの build.gradle.kts には setup.py の設定ブロックを書かない。

| モジュール | 種類 | 確かめること |
|---|---|---|
| `jvm` | Kotlin/JVM | Sequence / Iterable の両方、transform あり・なし (Pair / Triple)、遅延評価、最大 6 個 |
| `kmp` | Kotlin Multiplatform (jvm) | `commonMain` に生成されて `commonTest` から使える |
| `tuple` | Kotlin/JVM + kotlin-tuple | kotlin-tuple skill の setup.py と `generateTuple` で置いた Tuple を setup.py が見つけ、Tuple を返す overload が出る |

ほかに見ること:

- setup.py の 2 回目が何もファイルを変えない (冪等)
- Tuple の最大より大きい `--max` は終了 3 (`max-exceeds-tuple`) になる
- 2 回目のビルドで configuration cache が再利用される
- `allWarningsAsErrors = true` で生成コードに警告が出ない

CI は `.github/workflows/kotlin-cartesian-product-check.yml`。
