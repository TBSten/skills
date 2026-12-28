# platform / Android

Android アプリならフレームワーク（Jetpack Compose・Compose Multiplatform の Android ターゲットなど）に依らず同じになる構成: 受け口への届かせ方・debug ビルドだけに入れる仕組み・release の検査。画面側の作り方はフレームワークのファイル（`references/catalog.md` §1）。

検証状況: Jetpack Compose（`references/frameworks/compose.md`）と Compose Multiplatform の Android ターゲット（`references/frameworks/cmp.md`）で、下の構成をエミュレータ（API 36）で確かめた。`adb reverse` はエミュレータで、LAN + トークンはエミュレータから開発機の LAN の IP へ確かめた。USB の実機・View（XML）だけのアプリ・ほかのフレームワークは未検証。

ひな形: `assets/templates/platforms/android/`（`AndroidManifest.xml`・`res/xml/feedback_network_security_config.xml`。どちらも `app/src/debug/` と同じ並び）

## 1. 受け口に届かせる

端末からリポジトリには書けないので、開発機の HTTP の受け口（`references/platforms/receiver-node.md`）に 1 件ごとに `POST /__feedback` する。WebSocket は使わない。

| つなぎ方 | 受け口の URL（端末から） | 受け口の起動 |
|---|---|---|
| エミュレータ | `http://10.0.2.2:7373/__feedback` | そのまま（`127.0.0.1` に bind） |
| USB の実機 | `adb reverse tcp:7373 tcp:7373` のあと `http://localhost:7373/__feedback`（エミュレータで確かめた。USB の実機は未検証） | そのまま |
| 同じ LAN の実機 | `http://<開発機の LAN の IP>:7373/__feedback` | 作業中だけ LAN に出す（下）。トークン無しは 401 |

作業中だけ LAN に出す（`references/concepts/architecture.md` §6）:

1. `FEEDBACK_HOST=0.0.0.0 FEEDBACK_TOKEN=<長い乱数> FEEDBACK_REPO_ROOT=<導入先> node core/feedback-dev-server.mjs`。トークンが無いと起動しない。
2. 開発機の `~/.gradle/gradle.properties` に `feedback.endpoint=…`・`feedback.token=…`（§2 の `buildConfigField` が読む。コミットしない）。`src/debug/res/xml/feedback_network_security_config.xml` に開発機の IP の `<domain>` を足す（cleartext は IP ごとに許す）。
3. 終わったら受け口を止め、debug の設定から IP を消す。

## 2. debug ビルドだけに入れる

- **コードは `src/debug/`**、release には `src/release/` に同じ形の no-op を置く。main から呼ぶものは両方に在るので、同じコードがコンパイルできる。
- **権限と通信の設定は `src/debug/AndroidManifest.xml` だけ**: INTERNET（main に無い場合）・`networkSecurityConfig`（cleartext は `10.0.2.2`・`localhost`・`127.0.0.1` だけ）。main に `networkSecurityConfig` があるなら、debug 版を `src/debug/res/xml/` に同じ名前で置いて上書きする。
  - 置き方: ひな形の `AndroidManifest.xml` を `app/src/debug/`、`feedback_network_security_config.xml` を `app/src/debug/res/xml/` に置く。
- **送信先と鍵は debug の `buildConfigField` だけ**（既定値を持たない）:

  ```kotlin
  android {
      buildFeatures { buildConfig = true }
      buildTypes {
          debug {
              buildConfigField("String", "FEEDBACK_ENDPOINT", "\"${providers.gradleProperty("feedback.endpoint").orNull ?: ""}\"")
              buildConfigField("String", "FEEDBACK_TOKEN", "\"${providers.gradleProperty("feedback.token").orNull ?: ""}\"") // LAN に出すときだけ
          }
      }
  }
  ```

  値の渡し方: `./gradlew :app:installDebug -Pfeedback.endpoint=http://10.0.2.2:7373/__feedback`、または開発機の `~/.gradle/gradle.properties`（全プロジェクトに効くので、ほかのアプリと受け口のポートが被らないようにする）。どちらもコミットしない。BuildConfig の package は `namespace` で決まる。
- `BuildConfig.DEBUG` などの実行時の判定は保険。
- **確かめる**: `./gradlew :app:assembleRelease :app:assembleDebug && bash "${CLAUDE_SKILL_DIR}/scripts/check-android-release.sh" app/build/outputs/apk/release/app-release.apk app/build/outputs/apk/debug/app-debug.apk`。dex・resources・manifest を grep し、release の manifest に cleartext の許可が無いこと、debug だけの権限が release に無いことを見る。debug の APK に掛けると見つかる（検査が効いていることの確認）。検証では R8 ありの release で、部品の名前の文字列も消えていた。Kotlin の文字列が UTF-16LE で入るターゲットもあるので、`check-no-feedback-in-prod.sh` は UTF-16LE でも探す。
- ストア審査と個人情報（画面・ログに個人データが写る）に注意する。

## 3. 既存の基盤を探す

| 基盤 | 探すもの | 使い方 |
|---|---|---|
| デバッグ基盤 | debug drawer・Hyperion・通知から開く debug 画面・`src/debug/` の Activity | その項目からモードに入る（`references/concepts/policies.md` §2） |
| ログ基盤 | Timber・`Log.*` | Timber の Tree でバッファし、`getRecentLogs` で読む |

## 4. この環境の注意

- 受け口を止めるときは `lsof -ti tcp:<ポート> -sTCP:LISTEN` で受け口だけの PID を取る（`-sTCP:LISTEN` を付けないと、エミュレータの `netsimd` の接続も出る）。
- 自動操作: `uiautomator dump` で画面の文字と bounds が取れる。日本語の `adb shell input text` は通らないので、確認のコメントは英数字にした。
- 検証では既存の AVD の空き容量が足りず「not enough space」でインストールに失敗した。既存の AVD は消さず、`disk.dataPartition.size` を大きくした使い捨ての AVD を作った。
