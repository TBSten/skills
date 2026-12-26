# kotlin-maven-central-publish Prompt

[English](./kotlin-maven-central-publish.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin/KMP プロジェクトに Maven Central (Sonatype Central Portal) への公開設定を入れる、一回限りのプロンプト。
Vanniktech Maven Publish を使う convention plugin (buildSrc / build-logic)、GPG 署名、GitHub Actions のワークフローをまとめて設定する。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-maven-central-publish/PROMPT.md を取得して、その指示に従って実行して
```

インストール不要で使える。繰り返し使うなら、スキル版 [kotlin-maven-central-publish](../skills/kotlin-maven-central-publish.ja.md) を `gh skill install tbsten/skills kotlin-maven-central-publish` で入れる。

## 実行すると起きること

1. Group ID・バージョン・公開対象モジュールなど、プロジェクトの情報を確かめる
2. [`scripts/setup-publish.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-publish.sh) を取得して実行し、version catalog への追記、convention plugin、`.github/workflows/publish.yml` / `publish-check.yml` を生成する
3. 公開対象の各モジュールに convention plugin を適用し、`./gradlew publishToMavenLocal` で確かめる
4. [`scripts/setup-secrets.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-secrets.sh) を取得して実行し、GPG 鍵の生成から 5 つの GitHub Secrets の登録までを対話式で進める

手作業で残るのは、Sonatype Central Portal での User Token の発行だけである。

## 前提条件

- Kotlin プロジェクト (KMP または JVM) で、Gradle + version catalog を使っている
- GitHub でホスティングされている (GitHub Actions を使う)
- bash / git / curl が使える
- script が使えない環境では、[references/gpg-setup.md](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/references/gpg-setup.md) / [references/github-secrets.md](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/references/github-secrets.md) の手順で手作業で進める
