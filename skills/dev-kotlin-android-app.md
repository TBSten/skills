# dev-kotlin-android-app

[日本語](./dev-kotlin-android-app.ja.md)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that starts a Kotlin Multiplatform project containing an Android app and keeps its setup up to date afterwards.
It recommends platforms and installs the TBSten skills and rules the project needs, along with the libraries you add without a second thought. The setup of each installed skill is left to that skill.

## Installation

Run the following at the git root of the project to install it in the project's `.claude/skills/`. Everyone on the team and CI then use the same version.

```bash
gh skill install tbsten/skills dev-kotlin-android-app --agent claude-code --scope project
```

`gh skill` is a preview feature of GitHub CLI 2.90 or later. This skill also uses `gh skill` when it installs other skills.

## Usage

The skill picks one of two modes from what you ask.

| Mode | Example request | What it does |
|---|---|---|
| setup | "Start a new Android app project", "Install the skills this app needs", "Add the standard libraries" | Decides the platforms, picks and installs the skills / rules / libraries needed, and hands over to the setup of each skill |
| verify | "Check the project setup", "Catch up with skill updates" | Looks for updates and renames of the installed skills / rules, newly added parts and missing platforms, and updates or adds the ones you pick |

Call it when you start a project, when you want to review its setup, and when you want to take in skill updates.

```mermaid
flowchart LR
  A[inspect<br/>read the state] --> B[plan<br/>platforms and parts]
  B --> C[platforms / decline<br/>record decisions]
  C --> D[install<br/>via gh skill]
  D --> E[setup of each skill]
  F[verify<br/>updates, renames, new parts] --> G[update / install]
  G --> E
```

## Platform recommendation

Even when the product is Android only, it recommends adding Desktop (JVM) and Web (wasmJs) targets for development.

- **Desktop** — Check composables quickly in a JVM window without a device or emulator (for example the PreviewRoot panel of kotlin-style). Run snapshot tests and UI tests on Linux in CI
- **Web** — If the web version is built for each PR and published as an artifact or on Pages, reviewers can try the screens in a browser. Verify screens an agent built with browser automation

Platforms you decline are recorded in the project and not recommended again by verify.

## Parts it installs

There are three kinds of parts: skills, rules and libraries. The list of skills and rules is built from the value each skill / rule writes in its own frontmatter. Since this skill does not keep a hand-written list, a newly added skill cannot be left out.
Libraries have no frontmatter, so they are written by hand in [`assets/libraries.json`](./dev-kotlin-android-app/assets/libraries.json).

| Value | Meaning | Skills / rules (as of 2026-12) | Libraries (as of 2026-12) |
|---|---|---|---|
| `always` | Always recommended to projects it applies to | kotlin-style, kotlin-error-handling, dev-kmp-snapshot-testing, rule kmp-snapshot-testing | kotlinx-datetime, kotlinx-serialization, kotlinx-coroutines, Turbine, Kermit, Ktor client, Coil, DataStore, Metro, detekt, androidx lifecycle, Navigation 3 |
| `recommended` | Recommended (fine to decline) | feedback-mode, rule kmp-layered-architecture | Arrow (core, fx-coroutines, optics), uri-kmp, kotlinx-collections-immutable |
| `on-demand` | Installed when the need comes up | simple-loader, navigation3-main-tab, kotlin-tuple, kotlin-cartesian-product, pr-fix-loop | Mokkery, Okio, Compose Unstyled, Composables UI |

Parts that require KMP or Compose are not recommended to projects that do not meet the requirement.

Elements with no skill yet (creating the KMP template, converting an Android-only project to KMP, Compose Hot Reload on Desktop, a web preview for each PR) are only reported to the user as not covered yet.

## How libraries are installed

The script looks up the latest stable version of each library on Maven Central (Google Maven for DataStore) and installs it as follows.

- Writes it to `[versions]` `[libraries]` `[plugins]` in `gradle/libs.versions.toml`. If a library with the same coordinate (group and artifact) or a version with the same name already exists, it uses that
- Adds plugins at the end of the module's `plugins { }` (some plugins fail if placed before the Kotlin plugin)
- Adds dependencies to the `dependencies { }` of each source set. Per-platform ones (such as Ktor engines) are added only for the platforms the project has. A non-KMP project gets them in `dependencies { }`
- Installs the libraries a library needs first (kotlinx-serialization for Ktor, Ktor for Coil)
- When there are two or more candidate modules, decides with the user which module to add them to

detekt is installed at the latest 2.x (still alpha). It creates the config file `config/detekt/detekt.yml` (allowing PascalCase for composable functions and const val) if missing, and makes `./gradlew detekt` run the per-source-set checks even in KMP.

Things written differently in each project, such as the desugaring setup or where DataStore keeps its file, are listed by the script as remaining work, and the AI does them.
Bumping library versions is left to Renovate or Dependabot, not this skill.

kotest is not in the library list, because dev-kmp-snapshot-testing installs it together with its plugin and dependencies.

## What verify checks

| Item | Content |
|---|---|
| Update of this skill | Updates it first and runs verify again with the new list of parts |
| Skill updates | Lists skills with a newer version via `gh skill update --dry-run` |
| Rule changes | Compares the installed rule text with the latest in the repo |
| Renames | Finds skills still installed under an old name and installs the new name |
| New parts | `always` / `recommended` parts added since the last run (libraries included) |
| Platforms | Development platforms the project does not have yet |

`verify --fail-on-actions` exits with code 3 when there is something to do. Run it periodically in CI as a signal that the setup is getting stale.

## Recorded file

It writes the chosen platforms, installed parts and declined parts to `<project>/.claude/dev-kotlin-android-app.json`. Commit it to share it.

```json
{
  "platforms": ["android", "desktop", "web"],
  "selected": ["kotlin-error-handling", "kotlin-style"],
  "declined": ["platform:web"]
}
```

## Adding a skill / rule to this repository

A skill / rule whose group is `Kotlin / Android アプリ開発` must write a `dev-kotlin-android-app` value in its frontmatter (`none` if it should not be recommended). Skills / rules in other groups are listed only when they write one.

```yaml
metadata:
  status: Experimental
  group: Kotlin / Android アプリ開発
  dev-kotlin-android-app: always
  dev-kotlin-android-app-requires: kmp compose
```

- Running [`scripts/marketplace/generate.sh`](../scripts/marketplace/generate.sh) also rebuilds the list of parts ([`skills/dev-kotlin-android-app/assets/catalog.json`](../skills/dev-kotlin-android-app/assets/catalog.json))
- CI rejects a missing value and an ID that disappeared from the list without a record. Record a disappeared ID in `renames` of [`assets/base.json`](./dev-kotlin-android-app/assets/base.json) if it was renamed, or in `removed` if it was dropped
- To add a library, write it in [`assets/libraries.json`](./dev-kotlin-android-app/assets/libraries.json) and add code using it to the test in [`scripts/dev-kotlin-android-app/check/library-build/`](../scripts/dev-kotlin-android-app/check/library-build/)

## Requirements and known limitations

- GitHub CLI 2.90 or later (`gh skill`). Skills are installed from the main branch of TBSten/skills
- For a new project, the user creates the template with the official KMP wizard (the wizard has no API a script can call)
- Skills installed as a plugin (`/plugin install tbsten-kotlin-android-app@tbsten-skills`) are not checked for updates. Updating the plugin brings them up to date
- Verification status: `scripts/dev-kotlin-android-app/check/run.sh --online --build` confirmed the following (CI is [`.github/workflows/dev-kotlin-android-app-check.yml`](../.github/workflows/dev-kotlin-android-app-check.yml)). Handing over to the setup of each skill has not been run on a real project yet
  - Platform detection, recording and recommendation
  - Installing real skills and rules with gh skill, verify finding an update, and the update no longer showing after update
  - With `--build`, installing every library in the list into a Compose Multiplatform project, and building and testing code that uses each one, with detekt passing (Kotlin 2.5.0, Compose Multiplatform 1.13.0). Only the JVM target was checked; the Android, iOS and Web targets have not been run yet
