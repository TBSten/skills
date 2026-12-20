# kmp-error-handling

[日本語](./kmp-error-handling.ja.md)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill for error handling and warning detection in Kotlin Multiplatform / Android (Compose) projects.
It puts the base code and a convention rule into the project, and finds the abnormal cases of a given function and adds handling for them.

## Install

```bash
gh skill install tbsten/skills kmp-error-handling
```

## Usage

The skill picks one of four modes from what you ask.

| Mode | Example request | What it does |
|---|---|---|
| setup | "Set up the error handling base" | Places the base code where each layer belongs and installs the conventions as `.claude/rules/kmp-error-handling.md` |
| fix-abnormal-cases | "Find the abnormal cases of `UserRepository.fetch` and handle them" | Lists what can go wrong, sorts each case into Error / Warning / retry / recover, changes the code and adds tests |
| add-error | "Add a billing error to `AppError`" | Picks a free error code, adds the subclass, and updates `toAppError()` and the tests |
| review | "Review the error handling on this branch" | Finds violations with a script, reads for what the script cannot catch, and reports one finding per line |

## Conventions in short

1. **AppError** — an error model as a `sealed class`, with error codes (1xxx=network, 2xxx=auth, 3xxx=data, 9xxx=other) and `shouldAutoRetry` for transient failures
2. **Error mapping** — at the data layer boundary, raw exceptions are turned into `AppError` with `toAppError()`, exactly once
3. **CancellationException** — always rethrown. Inside suspend functions, use `runSuspendCatching` instead of `runCatching`
4. **HandleError / HandleWarning** — failures that stop the operation go to Error; cases where processing can go on but should be detected go to Warning
5. **Retry and recovery** — extension functions on `suspend () -> R` (`retryIf` / `retryWithBackoff` / `recover` / `timeout` and more) chained together

The full conventions are in [`references/conventions.md`](./kmp-error-handling/references/conventions.md). setup adds a table of where the files were placed and installs it as the rule.

## Files placed by setup

| File | Content | Layer |
|---|---|---|
| [`AppError.kt`](./kmp-error-handling/assets/kotlin/AppError.kt) | Error model | domain |
| [`HandleError.kt`](./kmp-error-handling/assets/kotlin/HandleError.kt) / [`HandleWarning.kt`](./kmp-error-handling/assets/kotlin/HandleWarning.kt) | Handler interfaces | domain |
| [`RunSuspendCatching.kt`](./kmp-error-handling/assets/kotlin/RunSuspendCatching.kt) | `runCatching` replacement for suspend code | domain |
| [`SuspendFunctionChain.kt`](./kmp-error-handling/assets/kotlin/SuspendFunctionChain.kt) | 9 utilities such as retry | domain |
| [`ToAppError.kt`](./kmp-error-handling/assets/kotlin/ToAppError.kt) | Exception to `AppError` mapping (Ktor 3 example) | data |
| [`HandleErrorDefault.kt`](./kmp-error-handling/assets/kotlin/HandleErrorDefault.kt) | UI implementation (an error list Compose can observe) | ui |
| [`ErrorHandlingProviders.kt`](./kmp-error-handling/assets/kotlin/ErrorHandlingProviders.kt) | DI bindings (Metro example) | app |
| [`HandleErrorForTest.kt`](./kmp-error-handling/assets/kotlin/HandleErrorForTest.kt) | Test fakes (Error / Warning) | test |

- The AI looks at the project and decides the place (source set and package) for each layer; the script copies the files, replaces the package and adds imports between layers
- A project without separate layers can put everything in one place
- When the HTTP client or DI differs from the examples, the AI rewrites only the TODOs the script reports

## Bundled scripts

| Script | Mode | What it does |
|---|---|---|
| [`setup.py`](./kmp-error-handling/scripts/setup.py) | setup | Places the base code and the rule. A second run changes nothing, and files edited by hand are not overwritten without `--force` |
| [`check.py`](./kmp-error-handling/scripts/check.py) | review / fix-abnormal-cases | Finds `runCatching` in suspend code, `catch (e: Exception)` that does not rethrow `CancellationException`, and empty catch blocks. Can look at a diff only |
| [`error_codes.py`](./kmp-error-handling/scripts/error_codes.py) | add-error | Lists the error codes in `AppError.kt` and the next free code of each category |

## Verification status

`scripts/kmp-error-handling/check/run.sh` (CI: `.github/workflows/kmp-error-handling-check.yml`) checks the following.

- setup.py places the base code into 4 Kotlin/JVM modules (domain, data, ui, testing), and it compiles with Kotlin 2.5.0, Ktor 3.6.3 and Compose runtime 1.13.1
- Code written the fix-abnormal-cases way (`toAppError()` at the boundary, `retryIf`, Warning, `invokeSuspend`) passes its tests, and cancellation is not treated as an Error
- check.py finds exactly what the fixture expects
- With the skill installed in the project's `.claude/skills/`, setup.py and check.py ignore the `.kt` files bundled with the skill

In addition, an AI ran setup and fix-abnormal-cases end to end, following the steps, on a small sample project with an order list. It found 15 abnormal cases, changed the code, and the 15 tests it added passed.

`ErrorHandlingProviders.kt` (Metro) and behavior on real Android and iOS devices are not verified.

## Migrating from the old rule

The content of the rule `kmp-error-handling` (Archived) with the same name moved into the rule that this skill's setup installs.
In a project that had the rule installed, delete `.claude/rules/kmp-error-handling.md` and `docs/error-handling/`, then run setup.
If the base code already lives in your project, setup finds it and stops, so you can choose to keep using it.
