# kotlin-maven-central-publish

[日本語](./kotlin-maven-central-publish.ja.md)

A skill that sets up publishing to Maven Central (Sonatype Central Portal) for Kotlin/KMP projects.
It sets up the Vanniktech Maven Publish plugin, GPG signing, and GitHub Actions workflows in one go.

## Install

```sh
gh skill install tbsten/skills kotlin-maven-central-publish
```

## Usage

Ask your AI agent:

```
Publish this library to Maven Central
Set up Maven Central publishing
Make publishToMavenLocal work
```

The agent collects project information and runs these two scripts.

1. [`scripts/setup-publish.sh`](./kotlin-maven-central-publish/scripts/setup-publish.sh) generates the configuration files and workflows, and the convention plugin is applied to the modules to publish
2. [`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh) interactively creates a GPG key and registers the GitHub Secrets. These steps are hard to undo, so the skill runs them only when asked

The only manual step left is issuing the Sonatype Central Portal user token.
Existing files are never overwritten without `--force`.

## What gets generated

| File | Description |
|---|---|
| `<convention-dir>/src/main/kotlin/publish-convention.gradle.kts` | Convention plugin with Central Portal config, conditional signing, flat artifactId, and POM metadata (`<convention-dir>` = `buildSrc` by default, or e.g. `build-logic`) |
| `<convention-dir>/build.gradle.kts` | Puts Vanniktech Maven Publish and the Kotlin (/ Android) Gradle plugin on the convention build's classpath |
| `<convention-dir>/settings.gradle.kts` | Imports the root version catalog and declares repositories |
| `gradle/libs.versions.toml` | Updated with the Maven Publish plugin and (optionally) your library version |
| `.github/workflows/publish.yml` | Publishes when a GitHub Release is created. Checks that the tag matches the version and that it is not a SNAPSHOT. Manual runs can choose dry-run / stage-only |
| `.github/workflows/publish-check.yml` | Runs `publishToMavenLocal` on every PR to catch broken publishing config early |

GitHub URL, license, and developer info are inferred from `git remote` and the `LICENSE` file.

## Registered GitHub Secrets

| Secret | Description |
|---|---|
| `MAVEN_CENTRAL_USERNAME` | Sonatype Central Portal user token username |
| `MAVEN_CENTRAL_PASSWORD` | Sonatype Central Portal user token password |
| `SIGNING_KEY_ID` | GPG key short ID (last 8 hex digits of fingerprint) |
| `SIGNING_PASSWORD` | GPG key passphrase |
| `GPG_KEY_CONTENTS` | GPG private key in ASCII armor format |

## Prerequisites and limitations

- Kotlin project with Gradle and version catalog
- GitHub repository
- Sonatype Central Portal account with verified namespace. Legacy OSSRH is not supported
- GPG key for artifact signing ([`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh) can generate one)
- Signing is skipped only for `*ToMavenLocal` tasks. Publishing fails on CI when secrets are missing
- artifactId is derived from `project.path` (`:ksp:processor` → `ksp-processor`)

Manual steps for environments where the scripts cannot run, convention plugin options, the release flow, and common errors are in [`references/`](./kotlin-maven-central-publish/references/).
