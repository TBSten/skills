# kotlin-domain-model-check

`skills/kotlin-domain-model/` の script と KSP processor を、実際の Gradle ビルドで確かめる。CI は `.github/workflows/kotlin-domain-model-check.yml`。

```bash
scripts/kotlin-domain-model/check/run.sh                    # 確かめる
scripts/kotlin-domain-model/check/run.sh --keep             # 作業ディレクトリを残す
scripts/kotlin-domain-model/check/run.sh --update-expected  # scaffold_samples.py の出力を expected/ に書き直す (差分を見てからコミットする)
```

| パス | 中身 |
|---|---|
| `domain/model/` | model の例。primitive・java.time・value class・enum・sealed・自分自身を含む型・kotest に Arb の無い型 (`URI`) を含む。`coverage/` は Arb のある型を全部並べた検査用の型 |
| `domain/model/testing/` | `:domain:model:testing`。中身は run.sh が setup.py と scaffold_samples.py で置く |
| `feature/item/` | Samples・`arb()`・生成された Arb を使うテスト。`Shop` は organize (inventory.py / move_model.py) の対象 |
| `feature/home/` | `Shop` を別のモジュールから使う (inventory.py の `shared`、move_model.py の依存不足の検出) |
| `expected/{ksp,manual}/` | scaffold_samples.py の期待する出力 |
| `fixtures/{ksp,manual}/` | scaffold_samples.py が TODO にする所を手で埋めた Samples (sealed・自分自身を含む型など) |
| `variants/manual-testing.build.gradle.kts` | KSP を使わないときの `:domain:model:testing` |

クラウドの環境で Maven Central が 429 を返すときは、`~/.gradle/init.d` で `maven-central.storage-download.googleapis.com` にミラーする。
