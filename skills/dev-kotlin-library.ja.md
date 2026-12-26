# dev-kotlin-library スキル

[English](./dev-kotlin-library.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

普通の Kotlin / Kotlin Multiplatform ライブラリのプロジェクトを一式立ち上げる [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill。
convention plugin・バイナリ互換性チェック・Maven Central への publish・docs サイト・CI までを生成し、ローカルでビルド・テスト・publish が通ることまで確かめる。

## インストール

```bash
gh skill install tbsten/skills dev-kotlin-library
```

## 使い方

```
Kotlin Multiplatform ライブラリを新規作成して
```

スキルは名前・パッケージ・ターゲット・含めるもの (integrationTest / docs サイト / CI など) を順に確かめてから生成する。
生成は [`scripts/scaffold.sh`](./dev-kotlin-library/scripts/scaffold.sh)、ビルドの確認は [`scripts/verify.sh`](./dev-kotlin-library/scripts/verify.sh) が行うので、同じ入力なら毎回同じ結果になる。

ターゲットは次の 3 つから選ぶ。

| `--targets` | ターゲット |
|---|---|
| `standard` (既定) | android / jvm / js / wasmJs / iosArm64 / iosSimulatorArm64 |
| `full` | standard + macOS / watchOS / tvOS / Linux / Windows / androidNative / wasmWasi |
| `jvm` | `kotlin("jvm")` のみ。Android / Apple の設定と CI job は生成しない |

## 生成されるもの

| パス | 説明 |
|---|---|
| `<name>-core/` | 最初のライブラリモジュール。`explicitApi()`、opt-in マーカー、サンプル API と kotest の spec |
| `build-logic/` | convention plugin (`<name>.kmp` / `.jvm` / `.publish` / `.lint` / `.test`) を置く included build |
| `integrationTest/` | Maven 座標でライブラリに依存し、ローカルのソースで試す独立 Gradle ビルド (任意) |
| `docs/` | Astro Starlight のサイト (en / ja) と Dokka の API リファレンス (任意) |
| `.github/workflows/` | `ci.yml`、`publish.yml`、`docs.yml`、`clear-ci-cache.yml` (任意) |
| `README.md` / `README.ja.md` / `CLAUDE.md` / `.claude/rules/` | 人とエージェント向けのドキュメントと規約 |
| `.claude/skills/` | `bump-library-version` / `release-note` / `verify-changes` (任意) |

<details><summary>ビルド・品質・CI の中身</summary>

- **version catalog** — ライブラリ自身の版とビルド定数まで含めた SSoT
- **kotest** — `commonTest` の FreeSpec を全ターゲットで実行する
- **binary-compatibility-validator** — `apiDump` / `apiCheck`。KMP は klib も検証する
- **ktlint** — ルールは `.editorconfig` に置く
- **vanniktech maven-publish** — project path から座標を導出する。`publishToMavenLocal` では署名をスキップする
- **`ci.yml`** — lint / API チェック / プラットフォーム別テスト / publish の予行 / integrationTest / docs ビルドを並列に回す
- **`publish.yml`** — GitHub Release の `published` で起動する。tag と catalog の版が一致するかを確かめてから Maven Central に publish する
- **`docs.yml`** — Dokka + Starlight をビルドして GitHub Pages にデプロイする

各手法をどのライブラリから持ってきたか、なぜ入れたかは [`references/techniques.md`](./dev-kotlin-library/references/techniques.md) にある。

</details>

## 前提条件と制約

- macOS では Xcode が入っている時だけ Apple ターゲットを有効にする。`-PenableAppleTargets=true` / `-PdisableAppleTargets=true` で上書きできる
- 利用側に必要な Kotlin は、JVM / Android なら 2.2 以上、JS / Wasm / Native ならライブラリのビルドに使った版以上
- このスキルが作るのは普通のライブラリの土台だけである。次のものは専用の skill に任せる (ここで生成したプロジェクトに重ねて使える)
  - [`dev-ksp-plugin`](./dev-ksp-plugin.ja.md) — KSP の symbol processor
  - [`kotlin-compiler-plugin`](./kotlin-compiler-plugin.ja.md) — Kotlin の compiler plugin
  - [`dev-kmp-snapshot-testing`](./dev-kmp-snapshot-testing.ja.md) — snapshot テストと property-based テスト
  - [`kotlin-maven-central-publish`](./kotlin-maven-central-publish.ja.md) — publish 用の GPG 鍵と GitHub Secrets
  - [`dev-intellij-plugin`](./dev-intellij-plugin.ja.md) — IntelliJ plugin
