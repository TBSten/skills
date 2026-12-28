# dev-kotlin-android-app

[日本語](./dev-kotlin-android-app.ja.md)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that starts a Kotlin Multiplatform project containing an Android app and keeps its setup up to date afterwards.
It recommends platforms and installs the TBSten skills and rules the project needs, the libraries you add without a second thought, and the `Json` configuration shared across the app (`AppJson`). The setup of each installed skill is left to that skill.

## Installation

Run the following at the git root of the project to install it in the project's `.claude/skills/`. Everyone on the team and CI then use the same version.

```bash
gh skill install tbsten/skills dev-kotlin-android-app --agent claude-code --scope project
```

`gh skill` is a preview feature of GitHub CLI 2.90 or later.

## Usage

The skill picks one of two modes from what you ask. Call it when you start a project, when you want to review its setup, and when you want to take in skill updates.

| Mode | Example request | What it does |
|---|---|---|
| setup | "Start a new Android app project", "Install the skills this app needs", "Add the standard libraries", "Add AppJson" | Decides the platforms, picks and installs the skills / rules / libraries / code needed, and hands over to the setup of each skill |
| verify | "Check the project setup", "Catch up with skill updates" | Looks for updates and renames of the installed skills / rules, newly added parts, missing platforms and the version of the katachi command, and updates or adds the ones you pick |

## What it does

### Platform recommendation

Even when the product is Android only, it recommends adding Desktop (JVM) and Web (wasmJs) targets for development.

- **Desktop** — Check composables quickly without a device or emulator. Run snapshot tests and UI tests on Linux in CI
- **Web** — If the web version is published for each PR, reviewers can try the screens in a browser. Verify screens an agent built with browser automation

Platforms you decline are recorded in the project and not recommended again by verify.

### Parts it installs

There are four kinds of parts (skills, rules, libraries and code), recommended at the following three levels. Parts that require KMP or Compose are not recommended to projects that do not meet the requirement.

| Value | Meaning | Skills / rules (as of 2026-12) | Libraries and code (as of 2026-12) |
|---|---|---|---|
| `always` | Always recommended to projects it applies to | kotlin-style, kotlin-error-handling, dev-kmp-snapshot-testing, katachi, rule kmp-snapshot-testing | kotlinx-datetime, kotlinx-serialization, kotlinx-coroutines, Turbine, Kermit, Ktor client, Coil, DataStore, Metro, detekt, androidx lifecycle, Navigation 3, Konsist, `AppJson`, a test that `AppJson` is used |
| `recommended` | Recommended (fine to decline) | feedback-mode, rule kmp-layered-architecture | Arrow (core, fx-coroutines, optics), uri-kmp, kotlinx-collections-immutable |
| `on-demand` | Installed when the need comes up | simple-loader, navigation3-main-tab, kotlin-tuple, kotlin-cartesian-product, pr-fix-loop | Mokkery, Okio, Compose Unstyled, Composables UI |

For libraries, the script looks up the latest stable version and writes it to `gradle/libs.versions.toml` and the `build.gradle.kts` of each module.
Things written differently in each project, such as the desugaring setup, are listed by the script as remaining work, and the AI does them.
Bumping library versions is left to Renovate or Dependabot, not this skill.

### `AppJson`

It settles on a single `Json` for the app and puts [`AppJson.kt`](./dev-kotlin-android-app/assets/kotlin/AppJson.kt) in `<app package>.json`.

| Setting | Reason |
|---|---|
| `ignoreUnknownKeys = true` | Released apps do not crash when the server adds a field |
| `coerceInputValues = true` | Reads an unknown enum value, or null for a non-null field, as the default value |
| `explicitNulls = false` | Reads a missing field as null and does not write null fields |
| `encodeDefaults = true` | Writes fields that still have their default value. The library omits them by default, so a value you meant to send never arrives |
| `exceptionsWithDebugInfo = false` | Keeps the JSON content out of exception messages, so no personal data ends up in logs |

Types without a serializer of their own are registered in [`AppSerializersModule.kt`](./dev-kotlin-android-app/assets/kotlin/AppSerializersModule.kt). The script adds them according to the libraries installed.

- **Arrow** — Registers `ArrowModule` and also adds its dependency (`arrow-core-serialization`)
- **kotlinx-collections-immutable** — The library has no serializers, so [`ImmutableCollectionsModule.kt`](./dev-kotlin-android-app/assets/kotlin/ImmutableCollectionsModule.kt) is added and registered
- **kotlinx-datetime, `kotlin.time`, `Uuid`, uri-kmp** — The types have their own serializers, so nothing needs to be registered. Only `TimeZone` has none, on purpose, so keep its `id` as a String

Put `@Contextual` on properties that use a registered type. To change only some of the settings, build on `AppJson`, as in `Json(AppJson) { explicitNulls = true }`.

### katachi and Konsist

[katachi](https://tbsten.github.io/katachi/) lets you define in Kotlin which files go where, and checks it with a test. [Konsist](https://docs.konsist.lemonappdev.com/) turns rules on how code is written into tests.

- **The katachi agent skill** — Installed from TBSten/katachi. Its setup (creating the verification module `:architecture-test` and the definition) is left to that skill. It comes last, because files added by other skills are checked too
- **The katachi command** — Checks whether it is on the machine and up to date. If it is missing or outdated, it tells you to run `brew install tbsten/tap/katachi` or `brew upgrade katachi`
- **`AppJsonUsageTest`** — A Konsist test that fails with a list of the lines using the library's own `Json` or Ktor's `json()` without arguments

`AppJsonUsageTest` goes in `:architecture-test`. Until that module exists, the test stays as a waiting part, and it is added after the katachi setup. In a project that declined katachi, a module with only Konsist, `:konsist-test`, is created for it.

`Json` written as a type (such as `class Api(private val json: Json)`) and `Json(AppJson) { }` are allowed.

<details>
<summary>Adding a skill / rule / library / code to this repository</summary>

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
- Write Kotlin code to put in the project in [`assets/code.json`](./dev-kotlin-android-app/assets/code.json), and a skill from another repo in `externalSkills` of [`assets/base.json`](./dev-kotlin-android-app/assets/base.json)

</details>

### What verify checks

| Item | Content |
|---|---|
| Update of this skill | Updates it first and runs verify again with the new list of parts |
| Skill updates | Lists skills with a newer version |
| Rule changes | Compares the installed rule text with the latest in the repo |
| Renames | Finds skills still installed under an old name and installs the new name |
| New parts | `always` / `recommended` parts added since the last run (libraries and code included) |
| The katachi command | Missing from the machine, or older than the latest version (not checked in CI) |
| Waiting parts | Konsist tests waiting for `:architecture-test` to be created |
| Unregistered serializers | A serializer of a library added later is missing from `AppSerializersModule` |
| Platforms | Development platforms the project does not have yet |

`verify --fail-on-actions` exits with code 3 when there is something to do. Run it periodically in CI as a signal that the setup is getting stale.

### Recorded file

It writes the chosen platforms, installed parts and declined parts to `<project>/.claude/dev-kotlin-android-app.json`. Commit it to share it.

```json
{
  "platforms": ["android", "desktop", "web"],
  "selected": ["kotlin-error-handling", "kotlin-style"],
  "declined": ["platform:web"]
}
```

## Requirements and known limitations

- Requires GitHub CLI 2.90 or later (`gh skill`). Skills are installed from the main branch of TBSten/skills
- For a new project, the user creates the template with the official KMP wizard (the wizard has no API a script can call)
- Elements with no skill yet (creating the KMP template, converting an Android-only project to KMP, Compose Hot Reload on Desktop, a web preview for each PR) are only reported to the user as not covered yet
- Skills installed as a plugin (`/plugin install tbsten-kotlin-android-app@tbsten-skills`) are not checked for updates. Updating the plugin brings them up to date
- Building and testing the libraries in the list was checked on the JVM target of a Compose Multiplatform project (Kotlin 2.5.0, Compose Multiplatform 1.13.0). The Android, iOS and Web targets have not been run yet
- The `AppJson` files were also checked to compile on the Android, iOS and Web (wasmJs) targets. Their tests were run on the JVM only
- `AppJsonUsageTest` looks for `Json` in the text of the code. It cannot find uses such as putting it in a variable of another name and passing that around
- Handing over to the setup of each skill has not been run on a real project yet
