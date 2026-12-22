# kotlin-maven-central-publish Prompt

[English](./kotlin-maven-central-publish.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

[kotlin-maven-central-publish スキル](../skills/kotlin-maven-central-publish.ja.md)を、一回だけ実行するプロンプトにしたもの。スキルをインストールせずに、Kotlin/KMP プロジェクトへ Maven Central の公開設定を入れる。設定するのは、Vanniktech Maven Publish を使う convention plugin (buildSrc / build-logic)、GPG 署名、Sonatype Central Portal 向けの GitHub Actions CI/CD ワークフローである。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-maven-central-publish/PROMPT.md を取得して、その指示に従って実行して
```

## やること

- プロジェクト情報の収集 (Group ID、バージョン、ライセンス、GitHub URL、開発者情報、公開対象モジュール)
- [`scripts/setup-publish.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-publish.sh) を `curl` で取得して実行する。この script は次をまとめて行う:
  - `gradle/libs.versions.toml` に Vanniktech Maven Publish プラグインを足す (すでにあれば何もしない)
  - convention plugin (buildSrc / build-logic) の `publish-convention.gradle.kts` を生成する。GitHub URL・ライセンス・開発者情報は `git remote` と `LICENSE` ファイルから推定して埋める
  - `.github/workflows/publish.yml` / `publish-check.yml` を生成する
- 公開対象の各モジュールに convention plugin を適用する (適用先はエージェントが判断する)
- `./gradlew publishToMavenLocal` でローカル動作確認
- [`scripts/setup-secrets.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-secrets.sh) を取得して実行する。この対話式の script が、GPG 鍵の生成、公開鍵のキーサーバーへの送信、秘密鍵の書き出し、`gh secret set` による 5 つの GitHub Secrets の登録までを自動で行う。手作業で残るのは、Sonatype Central Portal での User Token の発行だけ

## 参照ファイル

スキルをローカルにインストールする代わりに、次のファイルを GitHub から取得して使う。エージェントは script を読解・書き換え・再実装せず、そのまま実行する。setup script は、必要な `example/` テンプレートを GitHub raw から自分で取得する:

- [scripts/setup-publish.sh](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-publish.sh) — version catalog への追記・convention plugin (buildSrc / build-logic)・publish ワークフローの一括セットアップ
- [scripts/setup-secrets.sh](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-secrets.sh) — GPG 鍵 + GitHub Secrets の対話セットアップ (`--dry-run` 対応)
- [references/github-secrets.md](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/references/github-secrets.md) / [references/gpg-setup.md](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/references/gpg-setup.md) — script が使えない環境で手作業で進めるための手順書

## 関連

- スキル版: [skills/kotlin-maven-central-publish](../skills/kotlin-maven-central-publish.ja.md) — `gh skill install tbsten/skills kotlin-maven-central-publish` でインストール
