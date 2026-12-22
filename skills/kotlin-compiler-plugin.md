# kotlin-compiler-plugin

[日本語](./kotlin-compiler-plugin.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A Claude Code skill that helps you develop Kotlin K2 compiler plugins (FIR + IR).
It covers creating a new project, design consultation and review, adding or removing supported Kotlin versions, and collecting classes across modules.

## Installation

```bash
gh skill install tbsten/skills kotlin-compiler-plugin
```

## Usage

```
Set up a Kotlin compiler plugin project
Should this transformation be done in FIR or IR? Are there existing plugins doing something similar?
I want our compiler plugin to support Kotlin 2.4.0
I want to collect @Collectable classes across modules at compile time
```

From the request, the skill picks one of three modes.

| Mode | When to use |
|---|---|
| setup | Create a new compiler plugin project |
| dev | Consult on a design, look for precedents, review an implementation, add or remove supported Kotlin versions |
| collector | Build a mechanism that collects annotated classes from several modules at compile time |

## setup: create a new project

The bundled [`scripts/scaffold.sh`](./kotlin-compiler-plugin/scripts/scaffold.sh) copies the skeleton in [`example/`](./kotlin-compiler-plugin/example/) and replaces the names with your project name, package, Group ID and Plugin ID.
The AI then reviews the result and confirms that the build passes. You get:

- `compiler-plugin/`: the compiler plugin itself (FIR + IR extensions, an `enabled` CLI option)
- `gradle-plugin/`: a Gradle plugin that applies the compiler plugin
- `runtime/`: the Kotlin Multiplatform API declarations
- Tests: unit tests with kctfork and Kotest, JVM / KMP integration tests, and Gradle TestKit E2E tests
- `.github/workflows/`: CI, and a release that publishes to Maven Central on a tag push

The detailed steps are in [`references/setup/guide.md`](./kotlin-compiler-plugin/references/setup/guide.md).

## dev: design consultation, review, and adding or removing Kotlin versions

- **Find precedents**: searches 30+ existing compiler plugins for implementations close to what you want ([`references/dev/overview.md`](./kotlin-compiler-plugin/references/dev/overview.md))
- **Choose Extension Points**: proposes FIR / IR Extension Points that fit the requirements, and whether to handle it in FIR or IR
- **Review the implementation**: evaluates it against established patterns and a checklist
- **Add or remove Kotlin versions**: updates the compat modules and the CI matrix. If the project has no test infrastructure for this, copies the bundled scripts and workflow into it

With the deepwiki MCP, it also reads the latest source code of the reference plugins.
The detailed steps are in [`references/dev/guide.md`](./kotlin-compiler-plugin/references/dev/guide.md).

## collector: collect classes across modules

Collects annotated classes from several modules at compile time, with the same hint function pattern as [metro](https://github.com/ZacSweers/metro) and [koin-compiler-plugin](https://github.com/InsertKoinIO/koin-compiler-plugin).
It handles collection across modules, which KSP cannot do.
The AI asks about the project type and what to collect, then creates three modules: `annotations/`, `compiler-plugin/` and `gradle-plugin/`.

```kotlin
@Collectable(tag = "api-handler")
class UserApiHandler : ApiHandler { ... }

// The compiler generates the body
@CollectAll(tag = "api-handler")
fun collectApiHandlers(): List<KClass<*>>
```

How it works is in [`references/collector/architecture.md`](./kotlin-compiler-plugin/references/collector/architecture.md).

## Requirements and limitations

- Requires Kotlin 2.3.x or later (K2 compiler). It does not work with K1
- The Compiler Plugin API is not binary compatible across minor versions. You need to follow Kotlin version upgrades
- Adding or removing Kotlin versions needs multi-version infrastructure (compat modules or source set separation). If it is missing, add it with Step 4 of the setup mode guide
- `registerFunctionAsMetadataVisible()` and `referenceFunctions()`, which collector uses, are not stable. Both metro and koin use them, though
- The deepwiki MCP is optional

## Related

- [kitakkun/kotlin-compiler-plugin-skills](https://github.com/kitakkun/kotlin-compiler-plugin-skills) (MIT, by kitakkun): guides by topic on FIR / IR Extension APIs, the official test infrastructure, Gradle integration and multi-version support. This skill answers "which existing plugin does the same thing", and the kitakkun guides answer "how to write it with the current API". It links to them instead of copying their content
