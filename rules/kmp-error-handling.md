---
status: Archived
group: Kotlin / Android アプリ開発
---

# kmp-error-handling Rule

[Japanese](./kmp-error-handling.ja.md)

> **Archived:** This rule moved to the [kotlin-error-handling skill](../skills/kotlin-error-handling.md). Running the skill's setup adds the same conventions to the project as a rule.

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) rule for error handling and warning detection in Kotlin Multiplatform + Compose projects.

## Quick Start

### 1. Install the rule:

```bash
curl -fsSL \
  https://raw.githubusercontent.com/tbsten/skills/main/rules/install.sh | \
  bash -s -- kmp-error-handling
```

### 2. Start coding:

When you modify error handling related files (`domain/**/error/`, `domain/**/util/`, `data/`, `core/**/*Catching*`, `app/**/ErrorHandling*`, `ui/**/error/`), Claude Code will automatically enforce the error handling conventions.

## What it does

This is a **path-triggered rule**, loaded when files under specific paths are modified. It enforces consistent error handling patterns across a 4-layer KMP architecture:

### Key Conventions

1. **AppError sealed class** — Categorized error model with error codes (1xxx=Network, 2xxx=Auth, 3xxx=Data, 9xxx=Other) and `shouldAutoRetry` flag
2. **Error mapping** — Data layer converts raw exceptions (HTTP, IO, Serialization) to `AppError` via `toAppError()`
3. **CancellationException handling** — Always rethrown, never swallowed. Use `runSuspendCatching` instead of `runCatching` in suspend functions
4. **HandleError / HandleWarning** — Error and warning handlers. Their interfaces are defined in Domain, implemented in UI/Data, and combined in App via DI
5. **Retry/Recovery utilities** — retry, backoff, recover, timeout, measure as extension functions on `suspend () -> R`. They can be chained together

### Layer Responsibilities

| Layer | Responsibility |
|---|---|
| **Domain** | Define `AppError`, `HandleError`, `HandleWarning` interfaces; provide retry/recover utilities |
| **Data** | Map raw exceptions to `AppError`; implement `CrashlyticsHandleError` etc. |
| **UI** | Implement `HandleErrorDefault` with observable error list; use `handleError { }` in ViewModels |
| **App** | Wire DI bindings; compose multiple handlers with `plus` operator |

### Ready-to-copy implementations

The rule ships complete implementations under [`docs/error-handling/examples/`](./kmp-error-handling/docs/error-handling/examples/). Instead of having the AI re-implement them every time, copy the relevant file and rewrite the package name. The TODO comment at the top of each file says where it belongs.

| File | Content | Target layer |
|---|---|---|
| `AppError.kt` | Error model (sealed class, all subclasses) | Domain |
| `ToAppError.kt` | Exception → AppError mapping | Data |
| `RunSuspendCatching.kt` | runCatching alternative for suspend functions | Domain / Core |
| `SuspendFunctionChain.kt` | All 9 retry/recovery chain utilities | Domain |
| `HandleError.kt` / `HandleWarning.kt` | Handler interfaces | Domain |
| `HandleErrorDefault.kt` | Default UI implementation (observable error list) | UI |
| `ErrorHandlingProviders.kt` | DI bindings (written for Metro; rewrite them for the DI library you use) | App |
| `HandleErrorForTest.kt` | Test fakes (HandleErrorForTest / HandleWarningForTest) | Test code |

## Installed files

| File | Description |
|---|---|
| `.claude/rules/kmp-error-handling.md` | Rule definition (path-triggered) |
| `docs/error-handling/examples/*.kt` | Complete, copy-ready implementations of all conventions |

## Customization

After installation, adapt the error code categories and retry strategies to match your project's specific requirements.

> **Note:** Re-running the installer overwrites the installed files. Any local changes you made are lost, including those under [`docs/error-handling/`](./kmp-error-handling/docs/error-handling/).
