# preview-root-check

kotlin-style skill が同梱している `PreviewRoot` 一式 (`skills/kotlin-style/assets/preview-root/`) を、実際にコンパイルして UI テストで確かめる Gradle プロジェクト。
skill には「動かして確かめたものだけを載せる」ので、一式を変えたらここを通す。CI は `.github/workflows/kotlin-style-check.yml`。

```bash
cd scripts/kotlin-style/preview-root-check
./gradlew :desktop:test :android:testDebugUnitTest               # Material 3
./gradlew :desktop:test :android:testDebugUnitTest -Pmaterial=2  # Material 2
```

- 一式は手でコピーせず、利用者と同じ `preview_root.py install` で `build/generated/` に置く (task `installPreviewRoot`)。package とテーマの差し込みも一緒に確かめられる
- `:desktop` は Compose Multiplatform (desktop)、`:android` は Android + Robolectric。同じテスト (`src/test/`) を両方で回す
- Android だけにあるもの (`DarkThemeEnvironment`) のテストは `src/testAndroid/` に置く
- `src/test/.../DocSamples.kt` は、`references/preview-root/add-parameter.md` とルール `preview-root` に載せたコードをそのままコンパイルして動かす。ドキュメントのコードを変えたら、ここも合わせる
- 前提: JDK 17 以上、`python3`、Android SDK (`ANDROID_HOME` か `local.properties`)、Google Maven に届くネットワーク
- 版は `gradle/libs.versions.toml` にまとめてある
