# kotlin-maven-central-publish

[English](./kotlin-maven-central-publish.md)

Kotlin/KMP プロジェクトに Maven Central 公開設定を追加するスキル。Vanniktech Maven Publish プラグイン、GPG 署名、GitHub Actions CI/CD を一括セットアップする。

## インストール

```sh
gh skill install tbsten/skills kotlin-maven-central-publish
```

## 概要

このスキルは Kotlin / Kotlin Multiplatform プロジェクトの Maven Central 公開に必要な設定を自動生成する。機械的なセットアップは同梱の 2 つの script が担い、エージェントは script を読解・書き換え・再実装せずそのまま実行する:

- **[`scripts/setup-publish.sh`](./kotlin-maven-central-publish/scripts/setup-publish.sh)** — 次の 3 つを一括で行う。
  - version catalog に、Vanniktech Maven Publish プラグインと自ライブラリのバージョンを足す (すでにあれば何もしない)。プラグインのバージョンは、Gradle wrapper / Kotlin のバージョンと互換性のあるものを選ぶ
  - `buildSrc` や `build-logic` などの included build に convention plugin (`publish-convention.gradle.kts`) を生成する。GitHub URL・ライセンス・開発者情報は `git remote` と `LICENSE` ファイルから推定して埋める
  - GitHub Actions ワークフローを生成する。runner は Apple ターゲットの有無で選ぶ

  構成によっては書き換えが必要なプラグインの指定も報告する。再実行しても安全で、既存ファイルは `--force` なしでは上書きしない。結果は 1 行 JSON で出力する
- **[`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh)** — GPG 鍵の生成 → 公開鍵のキーサーバー送信 → 秘密鍵の書き出し → `gh secret set` による 5 つの GitHub Secrets 登録までを自動化する対話式の script。ユーザーが手で行う作業は、Sonatype Central Portal での User Token の発行だけが残る。`--dry-run` 対応

## 生成されるファイル

| ファイル | 説明 |
|---|---|
| `<convention-dir>/src/main/kotlin/publish-convention.gradle.kts` | Central Portal 連携・条件付き署名・フラットな artifactId・POM メタデータの convention plugin (`<convention-dir>` の既定は `buildSrc` で、`build-logic` なども使える) |
| `<convention-dir>/build.gradle.kts` | Vanniktech Maven Publish と Kotlin (/ Android) Gradle plugin を convention ビルドの classpath に載せる |
| `<convention-dir>/settings.gradle.kts` | ルートの version catalog の import と repositories 定義 |
| `gradle/libs.versions.toml` | Maven Publish プラグインと (任意で) 自ライブラリのバージョンを追加 |
| `.github/workflows/publish.yml` | GitHub Release をきっかけに公開する。tag とバージョンが一致すること、SNAPSHOT でないことを検証する。手動実行では dry-run / stage-only を選べる |
| `.github/workflows/publish-check.yml` | PR ごとに `publishToMavenLocal` を回し、公開設定の破損を早期検出 |

## 前提条件

- Gradle + version catalog を使用した Kotlin プロジェクト
- GitHub リポジトリ
- Sonatype Central Portal アカウント（namespace 登録済み）
- GPG 鍵（アーティファクト署名用。[`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh) で生成可能）

## 使い方

インストール後、以下のフレーズで呼び出す:
- 「Maven Central に公開したい」
- 「ライブラリを publish できるようにして」
- 「publishToMavenLocal できるようにして」

スキルはプロジェクト情報を収集し、[`scripts/setup-publish.sh`](./kotlin-maven-central-publish/scripts/setup-publish.sh) で設定ファイルを生成し、公開対象モジュールに convention plugin を適用する。続いて [`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh) で GPG 鍵と GitHub Secrets をセットアップする。[`references/gpg-setup.md`](./kotlin-maven-central-publish/references/gpg-setup.md) / [`references/github-secrets.md`](./kotlin-maven-central-publish/references/github-secrets.md) は、script が使えない環境で手作業で進めるための手順書である。

その他の参照ドキュメント:

- [`references/convention-options.md`](./kotlin-maven-central-publish/references/convention-options.md) — convention plugin の選択肢。buildSrc と build-logic の違い、署名方式、artifactId / coordinates、Dokka による javadoc を扱う。バージョンの SSoT (catalog か `VERSION_NAME` か、SNAPSHOT を使わない運用) と、古い Kotlin 利用者向けの `languageVersion` / `apiVersion` の下限も書いてある。Gradle plugin モジュールの公開 (`GradlePlugin`) も扱う
- [`references/release-flow.md`](./kotlin-maven-central-publish/references/release-flow.md) — ワークフローの設計理由と、tag push 駆動 + GitHub Release 自動生成の代替フロー
- [`references/troubleshooting.md`](./kotlin-maven-central-publish/references/troubleshooting.md) — よくあるエラー (classpath 競合、`SonatypeHost` 削除、`is final`、401、`BAD_PASSPHRASE` など)

## 技術的なポイント

- **Vanniktech Maven Publish** プラグイン (既定 0.37.0。古い Gradle / Kotlin では 0.35.0 / 0.34.0) — `SonatypeHost` は 0.34.0 で削除されたので `publishToMavenCentral()` を引数なしで呼ぶ
- **Sonatype Central Portal** をターゲット（レガシー OSSRH ではない）
- GPG 署名は**条件付き** — `*ToMavenLocal` タスクの時だけスキップ (タスク path の末尾セグメントで判定)。それ以外では署名するので、CI で Secrets が欠けていれば即失敗する
- artifactId は `project.path` から導出 (`:ksp:processor` → `ksp-processor`)。各モジュールは POM の name / description だけ上書きする
- Kotlin Gradle plugin を Vanniktech と同じ convention ビルドの classpath に載せる (0.36 以降必須)
- 公開は `publishAndReleaseToMavenCentral` タスクを `--no-configuration-cache` 付きで実行する

## 必要な GitHub Secrets

| Secret 名 | 説明 |
|---|---|
| `MAVEN_CENTRAL_USERNAME` | Sonatype Central Portal ユーザートークンのユーザー名 |
| `MAVEN_CENTRAL_PASSWORD` | Sonatype Central Portal ユーザートークンのパスワード |
| `SIGNING_KEY_ID` | GPG 鍵の短縮 ID（フィンガープリント末尾 8 桁） |
| `SIGNING_PASSWORD` | GPG 鍵のパスフレーズ |
| `GPG_KEY_CONTENTS` | GPG 秘密鍵の ASCII armor 形式 |
