---
status: Experimental
group: Kotlin ライブラリ/ツール開発
---

# kotlin-maven-central-publish Prompt

[日本語](./kotlin-maven-central-publish.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A one-shot prompt that sets up publishing to Maven Central (Sonatype Central Portal) for Kotlin/KMP projects.
It configures a convention plugin (buildSrc / build-logic) using Vanniktech Maven Publish, GPG signing, and GitHub Actions workflows in one go.

## Run

Paste the following into Claude Code (or any coding agent):

```
Fetch https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-maven-central-publish/PROMPT.md and follow its instructions
```

No install is needed. To use it repeatedly, install the skill version [kotlin-maven-central-publish](../skills/kotlin-maven-central-publish.md) with `gh skill install tbsten/skills kotlin-maven-central-publish`.

## What happens

1. Confirms project info such as the group ID, version, and modules to publish
2. Downloads and runs [`scripts/setup-publish.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-publish.sh), which adds the version catalog entry and generates the convention plugin and `.github/workflows/publish.yml` / `publish-check.yml`
3. Applies the convention plugin to each module to publish and verifies with `./gradlew publishToMavenLocal`
4. Downloads and runs [`scripts/setup-secrets.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-secrets.sh), which interactively goes from GPG key generation to registering all 5 GitHub Secrets

The only manual step left is issuing the Sonatype Central Portal user token.

## Prerequisites

- A Kotlin project (KMP or JVM) using Gradle + a version catalog
- Hosted on GitHub (GitHub Actions is used)
- bash / git / curl available
- Where the scripts cannot run, follow [references/gpg-setup.md](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/references/gpg-setup.md) / [references/github-secrets.md](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/references/github-secrets.md) to proceed by hand
