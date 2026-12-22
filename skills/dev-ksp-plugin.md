# dev-ksp-plugin Skill

[日本語](./dev-ksp-plugin.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that scaffolds a KSP plugin
(Symbol Processor) project in the layout [cream.kt](https://github.com/TBSten/cream) arrived at —
three modules, a four-layer processor, a golden-file test harness, and architecture rules that keep
the shape from drifting afterwards.

The mechanical work — copying [`example/`](./dev-ksp-plugin/example/), remapping directories into source sets, substituting
every placeholder, renaming the `Greeting*` / `Example*` files and installing the rules — is done
deterministically by [`scripts/scaffold.sh`](./dev-ksp-plugin/scripts/scaffold.sh) (with `--dry-run` / `--force` / `--skip-*` options), and
[`scripts/verify.sh`](./dev-ksp-plugin/scripts/verify.sh) runs the build checks (ksp tests, goldens, `jvmTest`, ktlint, BCV (binary-compatibility-validator) `apiCheck`) with
logs saved under `.local/tmp/`. The agent only confirms the inputs, runs the scripts, reviews the
placed files and reads the first goldens and API dumps.

A one-shot version that needs no install is available as the
[`ksp-plugin-setup` prompt](../prompts/ksp-plugin-setup.md).

## Quick Start

### 1. Install the skill:

```bash
gh skill install tbsten/skills dev-ksp-plugin
```

### 2. Ask your AI agent:

```
Set up a KSP plugin project.
```

## What Gets Set Up

### Module Structure

| Module | Description |
|---|---|
| `<project-name>-runtime/` | Annotation declarations **only** — zero runtime logic, so it targets every Kotlin platform. Published |
| `<project-name>-ksp/` | The processor. JVM only (a KSP limitation), written with context parameters. Published |
| `test/` | KMP integration tests: applies the processor for real and verifies generated code behaviour on every target |
| `buildLogic/` | Plugin build (`pluginManagement { includeBuild(...) }`) sharing the root version catalog: `buildLogic.lint` and `buildLogic.publish` conventions |

### Processor Layers

| Layer | Responsibility |
|---|---|
| root (`ksp/*.kt`) | Exactly three files: `SymbolProcessor`, `Provider`, `ProcessContext`. Orchestration only |
| `feature/<name>/` | One annotation, one directory, one entry point: discover → validate → call core |
| `core/<sub>/` | Project-specific generation, plus a leaf `core/error` exception hierarchy that depends on nothing else |
| `options/` | The KSP option model and its parsing, in one data class |
| `util/` · `util/ksp/` | Generic helpers only; the top level stays free of the KSP API |

Dependencies run one way: `feature → core → util`. The only dependency on the root layer allowed is
`feature → ProcessContext`. Feature-to-feature dependencies are forbidden.

### Testing Infrastructure

| Component | Description |
|---|---|
| kctfork | Real in-process Kotlin + KSP compilation for end-to-end tests |
| Facet golden files | One Markdown file per scenario holding input, options, exit code, console output and generated sources |
| Generator-driven snapshots | KotlinPoet-built scenario families crossed with every option combination; each combination is one test and one golden |
| Diagnostic goldens | The error message text itself is pinned, alongside the exit code |
| Konsist | Automatic enforcement of the layering (judged from imports), the root allow-list, and a per-file line budget |

### Build & CI

| File | Description |
|---|---|
| `gradle/libs.versions.toml` | Single source of truth, including the project's own version (Kotlin 2.4 / KSP 2.3 / AGP 9) |
| `buildLogic.publish` | Maven Central publishing shared by runtime / ksp: artifactId from the project path, POM from the module description, local publish without signing |
| `build.gradle.kts` | binary-compatibility-validator with klib validation freezes the published API in `api/*.api` |
| `gradle.properties` | Configuration cache + build cache, `ksp.incremental=false` |
| `test/build.gradle.kts` | The KSP × KMP workaround (and why the `*Test` KSP tasks must stay enabled); Android via the AGP 9 `com.android.kotlin.multiplatform.library` plugin |
| `.github/workflows/gradle.yml` | `matrix.include` to minimise runner cost, PR-only cancellation, report upload on failure, a single `final` status check |
| `.github/workflows/publish.yml` | Triggered by GitHub Release `published` (fires for pre-releases too); refuses a tag that differs from the catalog version or a `-SNAPSHOT` |
| `.run/` · `.gitignore` | IntelliJ run configs for the ksp tests and golden update; ignores for Gradle and AI-agent scratch files |

### Rules Installed Into Your Project

Five `.claude/rules/*.md` files are placed in the generated project, path-scoped so they load only
when the relevant files are being edited: the architecture table, the root/feature/core placement
rules, and the test conventions. They are paired with the Konsist specs — change the table, change
the specs.

## Key Concepts

### Diagnostics are reported, never thrown

User misuse becomes `logger.error(message, ksNode)` followed immediately by a `return`. Throwing
turns a clean COMPILATION_ERROR into an opaque KSP INTERNAL_ERROR and can leave a half-written file
behind. Every diagnostic carries a solution, not only a description of the problem.

### Per-annotation differences without `when`

`GenerateSourceAnnotation` is deliberately not `sealed`. Adding an annotation means adding one
implementation file and overriding only the rules that differ — no existing branch is edited.
Per-property rules are standalone function types passed to generators as ordinary parameters.

### Transactional generation

Every file goes through one write-out helper, and only that helper writes the `package` and import
boilerplate. It buffers the body first. If nothing was written, no file is opened — an empty `package` + `import`
file is worse than no file.

### Options parse lazily

Parsing in the processor's constructor turns a bad option value into an INTERNAL_ERROR whose message does not
explain the cause. Parsing inside `process()` makes it a reported COMPILATION_ERROR instead.

## Related Skills

- [`kotlin-maven-central-publish`](./kotlin-maven-central-publish.md) — the full Maven Central setup
  (GPG, secrets, Sonatype) this skill deliberately does not duplicate
- [`kotlin-compiler-plugin`](./kotlin-compiler-plugin.md) — for a Kotlin **compiler**
  plugin (FIR/IR) rather than a symbol processor
