---
status: Experimental
group: Kotlin ライブラリ/ツール開発
---

# kotlin-maven-central-publish Prompt

[日本語](./kotlin-maven-central-publish.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

One-shot prompt version of the [kotlin-maven-central-publish skill](../skills/kotlin-maven-central-publish.md). Sets up Maven Central publishing for Kotlin/KMP projects without installing the skill. It configures a convention plugin (buildSrc / build-logic) using Vanniktech Maven Publish, GPG signing, and a GitHub Actions CI/CD workflow targeting Sonatype Central Portal.

## Run

Paste the following into Claude Code (or any coding agent):

```
Fetch https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-maven-central-publish/PROMPT.md and follow its instructions
```

## What it does

- Collects project info (group ID, version, license, GitHub URL, developer info, target modules)
- Downloads and runs [`scripts/setup-publish.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-publish.sh) via `curl`. The script does the following in one go:
  - Adds the Vanniktech Maven Publish plugin to `gradle/libs.versions.toml` (does nothing if it is already there)
  - Generates `publish-convention.gradle.kts`, the convention plugin in buildSrc or build-logic. GitHub URL, license, and developer info are inferred from `git remote` and the `LICENSE` file
  - Creates the `.github/workflows/publish.yml` (release-driven publish) and `publish-check.yml` (PR `publishToMavenLocal`) workflows
- Applies the convention plugin to each module to be published (the agent decides which modules)
- Verifies locally with `./gradlew publishToMavenLocal`
- Downloads and runs [`scripts/setup-secrets.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-secrets.sh). This interactive script automates GPG key generation, sending the public key to keyservers, private key export, and registering all 5 GitHub Secrets via `gh secret set`. The only manual step left is issuing the Sonatype Central Portal user token

## Referenced files

Instead of installing the skill locally, the prompt fetches the following files from GitHub. The agent runs the scripts as-is, never reading into, rewriting, or reimplementing them. The setup script fetches the `example/` templates it needs from GitHub raw by itself:

- [scripts/setup-publish.sh](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-publish.sh) — one-shot setup of the version catalog entry, convention plugin (buildSrc / build-logic), and publish workflows
- [scripts/setup-secrets.sh](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/scripts/setup-secrets.sh) — interactive GPG key + GitHub Secrets setup (supports `--dry-run`)
- [references/github-secrets.md](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/references/github-secrets.md) / [references/gpg-setup.md](https://github.com/TBSten/skills/blob/main/skills/kotlin-maven-central-publish/references/gpg-setup.md) — manual instructions for environments where the scripts cannot run

## Related

- Skill version: [skills/kotlin-maven-central-publish](../skills/kotlin-maven-central-publish.md) — install with `gh skill install tbsten/skills kotlin-maven-central-publish`
