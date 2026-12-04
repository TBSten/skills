# setup-check

kotlin-style skill の `references/setup/*.md` に載せた設定を、小さな JVM プロジェクトで実際にビルドして確かめる。

```bash
scripts/kotlin-style/setup-check/run.sh
```

| 手順書 | ここで確かめること |
|---|---|
| `all-warnings-as-errors.md` | `kotlin { compilerOptions { allWarningsAsErrors = true } }` でコンパイルが通る |
| `android-config-object.md` | `buildSrc` の `AndroidConfig` を build ファイルから参照できる。`JavaVersion.toVersion`・`JvmTarget.fromTarget` で版を作れる |
| `kotest.md` | kotest の FreeSpec が JUnit Platform で実行される。`junit-vintage-engine` を足すと JUnit 4 のテストも一緒に実行される |

- Gradle wrapper は `../preview-root-check/` のものを使う
- 手順書のコードを変えたら、ここも合わせる。CI は `.github/workflows/kotlin-style-check.yml`
