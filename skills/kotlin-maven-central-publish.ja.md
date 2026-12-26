# kotlin-maven-central-publish

[English](./kotlin-maven-central-publish.md)

Kotlin/KMP プロジェクトに Maven Central (Sonatype Central Portal) への公開設定を入れるスキル。
Vanniktech Maven Publish プラグイン、GPG 署名、GitHub Actions のワークフローを一括でセットアップする。

## インストール

```sh
gh skill install tbsten/skills kotlin-maven-central-publish
```

## 使い方

AI エージェントに次のように頼む。

```
Maven Central に公開したい
ライブラリを publish できるようにして
publishToMavenLocal できるようにして
```

エージェントはプロジェクトの情報を集め、次の 2 つの script を実行する。

1. [`scripts/setup-publish.sh`](./kotlin-maven-central-publish/scripts/setup-publish.sh) が設定ファイルとワークフローを生成し、公開対象のモジュールに convention plugin を適用する
2. [`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh) が対話式で GPG 鍵を作り、GitHub Secrets を登録する。取り消しにくい操作なので、頼まれたときだけ行う

手作業で残るのは、Sonatype Central Portal での User Token の発行だけである。
既存のファイルは `--force` なしでは上書きしない。

## 生成されるファイル

| ファイル | 説明 |
|---|---|
| `<convention-dir>/src/main/kotlin/publish-convention.gradle.kts` | Central Portal 連携・条件付き署名・フラットな artifactId・POM メタデータの convention plugin (`<convention-dir>` の既定は `buildSrc` で、`build-logic` なども使える) |
| `<convention-dir>/build.gradle.kts` | Vanniktech Maven Publish と Kotlin (/ Android) Gradle plugin を convention ビルドの classpath に載せる |
| `<convention-dir>/settings.gradle.kts` | ルートの version catalog の import と repositories 定義 |
| `gradle/libs.versions.toml` | Maven Publish プラグインと (任意で) 自ライブラリのバージョンを追加 |
| `.github/workflows/publish.yml` | GitHub Release をきっかけに公開する。tag とバージョンが一致すること、SNAPSHOT でないことを検証する。手動実行では dry-run / stage-only を選べる |
| `.github/workflows/publish-check.yml` | PR ごとに `publishToMavenLocal` を回し、公開設定の破損を早期検出 |

GitHub URL・ライセンス・開発者情報は `git remote` と `LICENSE` ファイルから推定して埋める。

## 登録される GitHub Secrets

| Secret 名 | 説明 |
|---|---|
| `MAVEN_CENTRAL_USERNAME` | Sonatype Central Portal ユーザートークンのユーザー名 |
| `MAVEN_CENTRAL_PASSWORD` | Sonatype Central Portal ユーザートークンのパスワード |
| `SIGNING_KEY_ID` | GPG 鍵の短縮 ID（フィンガープリント末尾 8 桁） |
| `SIGNING_PASSWORD` | GPG 鍵のパスフレーズ |
| `GPG_KEY_CONTENTS` | GPG 秘密鍵の ASCII armor 形式 |

## 前提条件と制約

- Gradle + version catalog を使用した Kotlin プロジェクト
- GitHub リポジトリ
- Sonatype Central Portal アカウント（namespace 登録済み）。レガシーの OSSRH には対応しない
- GPG 鍵（アーティファクト署名用。[`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh) で生成可能）
- 署名を省くのは `*ToMavenLocal` タスクだけである。CI で Secrets が欠けていれば公開は失敗する
- artifactId は `project.path` から決まる (`:ksp:processor` → `ksp-processor`)

script が使えない環境での手順、convention plugin の選択肢、リリースの流れ、よくあるエラーは [`references/`](./kotlin-maven-central-publish/references/) にある。
