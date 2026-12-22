# kotlin-maven-central-publish

[日本語](./kotlin-maven-central-publish.ja.md)

Set up Maven Central publishing for Kotlin/KMP projects using Vanniktech Maven Publish plugin, GPG signing, and GitHub Actions CI/CD.

## Install

```sh
gh skill install tbsten/skills kotlin-maven-central-publish
```

## Overview

This skill automates the setup of Maven Central publishing for Kotlin and Kotlin Multiplatform projects. The mechanical setup is done by two bundled scripts, which the agent runs as-is (no reading, rewriting, or reimplementing):

- **[`scripts/setup-publish.sh`](./kotlin-maven-central-publish/scripts/setup-publish.sh)** — does these three in one go.
  - Adds the Vanniktech Maven Publish plugin and your library version to the version catalog (does nothing if they are already there). The plugin version is chosen to be compatible with the Gradle wrapper / Kotlin version
  - Generates the convention plugin (`publish-convention.gradle.kts`) in `buildSrc` or an included build such as `build-logic`. GitHub URL, license, and developer info are inferred from `git remote` and the `LICENSE` file
  - Creates the GitHub Actions workflows. The runner is chosen by whether Apple targets exist

  It also reports plugin requests that must be rewritten for the chosen layout. Safe to re-run; never overwrites existing files without `--force`; emits a one-line result JSON.
- **[`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh)** — interactive script that generates a GPG key, sends the public key to keyservers, exports the private key, and registers all 5 GitHub Secrets via `gh secret set`. The only remaining manual step is issuing the Sonatype Central Portal user token. Supports `--dry-run`.

## What Gets Generated

| File | Description |
|---|---|
| `<convention-dir>/src/main/kotlin/publish-convention.gradle.kts` | Convention plugin with Central Portal config, conditional signing, flat artifactId, and POM metadata (`<convention-dir>` = `buildSrc` by default, or e.g. `build-logic`) |
| `<convention-dir>/build.gradle.kts` | Puts Vanniktech Maven Publish and the Kotlin (/ Android) Gradle plugin on the convention build's classpath |
| `<convention-dir>/settings.gradle.kts` | Imports the root version catalog and declares repositories |
| `gradle/libs.versions.toml` | Updated with the Maven Publish plugin and (optionally) your library version |
| `.github/workflows/publish.yml` | Publishes when a GitHub Release is created. Checks that the tag matches the version and that it is not a SNAPSHOT. Manual runs can choose dry-run / stage-only |
| `.github/workflows/publish-check.yml` | Runs `publishToMavenLocal` on every PR to catch broken publishing config early |

## Prerequisites

- Kotlin project with Gradle and version catalog
- GitHub repository
- Sonatype Central Portal account with verified namespace
- GPG key for artifact signing ([`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh) can generate one)

## Usage

After installation, invoke with:
- "Publish this library to Maven Central"
- "Set up Maven Central publishing"
- "Make publishToMavenLocal work"

The skill collects project information, runs [`scripts/setup-publish.sh`](./kotlin-maven-central-publish/scripts/setup-publish.sh) to generate the configuration files, and applies the convention plugin to the modules to publish. It then runs [`scripts/setup-secrets.sh`](./kotlin-maven-central-publish/scripts/setup-secrets.sh) to set up GPG keys and GitHub Secrets. [`references/gpg-setup.md`](./kotlin-maven-central-publish/references/gpg-setup.md) and [`references/github-secrets.md`](./kotlin-maven-central-publish/references/github-secrets.md) are manual instructions for environments where the scripts cannot run.

Further references:

- [`references/convention-options.md`](./kotlin-maven-central-publish/references/convention-options.md) — buildSrc vs build-logic, signing strategies, artifactId / coordinates, version SSoT (catalog vs `VERSION_NAME`, no-SNAPSHOT policy), Dokka javadoc, the minimum `languageVersion` / `apiVersion` for older Kotlin consumers, publishing Gradle plugin modules (`GradlePlugin`)
- [`references/release-flow.md`](./kotlin-maven-central-publish/references/release-flow.md) — why the workflow looks the way it does, and the tag-push + auto GitHub Release alternative
- [`references/troubleshooting.md`](./kotlin-maven-central-publish/references/troubleshooting.md) — common errors (classpath conflicts, `SonatypeHost` removal, `is final`, 401, `BAD_PASSPHRASE`, ...)

## Key Technical Details

- Uses **Vanniktech Maven Publish** plugin (0.37.0 by default; 0.35.0 / 0.34.0 for older Gradle / Kotlin) — `publishToMavenCentral()` without `SonatypeHost` (removed in 0.34.0)
- Targets **Sonatype Central Portal** (not legacy OSSRH)
- GPG signing is **conditional** — skipped only for `*ToMavenLocal` tasks (judged by the last segment of the task path). All other tasks sign, so CI fails fast when secrets are missing
- artifactId is derived from `project.path` (`:ksp:processor` → `ksp-processor`); modules override only the POM name / description
- The Kotlin Gradle plugin shares the convention build's classpath with Vanniktech (required since 0.36)
- Publishing runs the `publishAndReleaseToMavenCentral` task with `--no-configuration-cache`

## Required GitHub Secrets

| Secret | Description |
|---|---|
| `MAVEN_CENTRAL_USERNAME` | Sonatype Central Portal user token username |
| `MAVEN_CENTRAL_PASSWORD` | Sonatype Central Portal user token password |
| `SIGNING_KEY_ID` | GPG key short ID (last 8 hex digits of fingerprint) |
| `SIGNING_PASSWORD` | GPG key passphrase |
| `GPG_KEY_CONTENTS` | GPG private key in ASCII armor format |
