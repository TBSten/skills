---
status: Archived
group: Kotlin / Android アプリ開発
---

# kmp-error-handling Rule

[Japanese](./kmp-error-handling.ja.md)

> **Archived:** This rule moved to the [kotlin-error-handling skill](../skills/kotlin-error-handling.md). Running the skill's setup adds the same conventions to the project as a rule.

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) rule for error handling and warning detection in Kotlin Multiplatform + Compose projects.

## Install

```bash
curl -fsSL \
  https://raw.githubusercontent.com/tbsten/skills/main/rules/install.sh | \
  bash -s -- kmp-error-handling
```

## Usage

No special request is needed. When you modify files under the following paths, Claude Code applies the error handling conventions (a path-triggered rule).

`domain/**/error/`, `domain/**/util/`, `data/`, `core/**/*Catching*`, `app/**/ErrorHandling*`, `ui/**/error/`

## Key Conventions

1. **AppError sealed class** — Classifies errors with an error code scheme (1xxx=network, 2xxx=auth, 3xxx=data, 9xxx=other) and a `shouldAutoRetry` flag
2. **Error mapping** — The Data layer converts HTTP / IO / serialization exceptions into `AppError` with `toAppError()`
3. **CancellationException handling** — Always rethrown. Inside suspend functions, use `runSuspendCatching` instead of `runCatching`
4. **HandleError / HandleWarning** — Interfaces defined in the Domain layer, implemented in the UI / Data layers, and composed via DI in the App layer
5. **Retry and recovery** — retry, backoff, recover, timeout and measure are chainable extension functions on `suspend () -> R`

Complete implementations that follow the conventions are bundled in [`docs/error-handling/examples/`](./kmp-error-handling/docs/error-handling/examples/).
Instead of having the AI implement them each time, copy the files you need and rewrite the package name. The target layer is written in a TODO comment at the top of each file.

## Customization and Cautions

- After installing, adjust the error code scheme and retry strategy to your project's requirements
- The DI binding example (`ErrorHandlingProviders.kt`) uses Metro. Rewrite it for the DI library you use
- Reinstalling overwrites the installed files. Local changes under [`docs/error-handling/`](./kmp-error-handling/docs/error-handling/) are lost
