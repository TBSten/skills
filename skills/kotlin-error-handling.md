# kotlin-error-handling

[日本語](./kotlin-error-handling.ja.md)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill for error handling and warning detection in Kotlin (Multiplatform / Android / JVM) projects.
It puts the base code and a rule describing the conventions into the project, and finds the abnormal cases of a given function and adds handling for them.

## Install

```bash
gh skill install tbsten/skills kotlin-error-handling
```

## Usage

The skill picks one of four modes from what you ask.

| Mode | Example request | What it does |
|---|---|---|
| setup | "Set up the error handling base" | Places the base code in the location decided for each layer and installs the conventions as `.claude/rules/kotlin-error-handling.md` |
| fix-abnormal-cases | "Find the abnormal cases of `UserRepository.fetch` and handle them" | Lists what can go wrong, sorts each case into Error / Warning / retry / recover, changes the code and adds tests |
| add-error | "Add a billing error to `AppError`" | Picks a free error code, adds the subclass, and updates `toAppError()` and the tests |
| review | "Review the error handling on this branch" | Finds violations with a script, reads the code to check what the script cannot catch, and reports one finding per line |

## What happens

### Example: finding and handling abnormal cases

This is part of the change for the request "Find the abnormal cases of `OrderRepository.fetchOrders` and handle them".
Before the change, every failure became an empty list and the screen showed "0 orders". Cancellation was swallowed as well.

```kotlin
// Before
class OrderRepository(private val api: OrderApi) {
    suspend fun fetchOrders(userId: String): List<Order> = try {
        api.fetchOrders(userId)
    } catch (e: Exception) {
        emptyList()
    }
}

// After
class OrderRepository(
    private val api: OrderApi,
    private val handleWarning: HandleWarning,
) {
    suspend fun fetchOrders(userId: String): List<Order> {
        val orders = suspend { runSuspendCatching { api.fetchOrders(userId) }.getOrElse { throw it.toAppError() } }
            .retryIf { it is AppError && it.shouldAutoRetry }
            .invoke()
        val (valid, broken) = orders.partition { it.id.isNotBlank() && it.total >= 0 }
        if (broken.isNotEmpty()) handleWarning("OrderRepository.fetchOrders: broken orders dropped", "count=${broken.size}")
        return valid
    }
}
```

The skill also outputs the table of abnormal cases it found and tests for each case.

| Abnormal case | Sorted into | Handling |
|---|---|---|
| Offline, timeout, 5xx | Retry, then Error | Retries with `retryIf`; once the retries run out, it throws `AppError`. The ViewModel's `handleError` receives it |
| 401, parse failure | Error | No retry: `AppError.Unauthorized` / `AppError.DataParse` |
| Order with a blank id or a negative total | Warning | Drop only that order, notify `handleWarning`, and show the rest |
| Cancellation when leaving the screen | Not an Error | `runSuspendCatching` rethrows it |

### Conventions it installs, in short

1. **AppError** — an error model as a `sealed class`, with error codes (1xxx=network, 2xxx=auth, 3xxx=data, 9xxx=other) and `shouldAutoRetry` for transient failures
2. **Error mapping** — at the data layer boundary, raw exceptions are turned into `AppError` with `toAppError()`, exactly once
3. **CancellationException** — always rethrown. Inside suspend functions, use `runSuspendCatching` instead of `runCatching`
4. **HandleError / HandleWarning** — failures that stop the operation go to Error; cases where processing can go on but should be detected go to Warning
5. **Retry and recovery** — extension functions on `suspend () -> R` (`retryIf` / `retryWithBackoff` / `recover` / `timeout` and more) chained together

The full conventions are in [`references/conventions.md`](./kotlin-error-handling/references/conventions.md). setup installs this text, plus a table of where the files were placed, as the rule.

### Files placed by setup

| File | Content | Layer |
|---|---|---|
| [`AppError.kt`](./kotlin-error-handling/assets/kotlin/AppError.kt) | Error model | domain |
| [`HandleError.kt`](./kotlin-error-handling/assets/kotlin/HandleError.kt) / [`HandleWarning.kt`](./kotlin-error-handling/assets/kotlin/HandleWarning.kt) | Handler interfaces | domain |
| [`RunSuspendCatching.kt`](./kotlin-error-handling/assets/kotlin/RunSuspendCatching.kt) | `runCatching` replacement for suspend code | common |
| [`SuspendFunctionChain.kt`](./kotlin-error-handling/assets/kotlin/SuspendFunctionChain.kt) | 9 utilities such as retry | common |
| [`ToAppError.kt`](./kotlin-error-handling/assets/kotlin/ToAppError.kt) | Exception to `AppError` mapping (Ktor 3 example) | data |
| [`HandleErrorDefault.kt`](./kotlin-error-handling/assets/kotlin/HandleErrorDefault.kt) | UI implementation (an error list Compose can observe) | ui |
| [`HandleErrorForTest.kt`](./kotlin-error-handling/assets/kotlin/HandleErrorForTest.kt) | Test fakes (Error / Warning) | test |

- The AI looks at the project and decides the place (source set and package) for each layer. [`scripts/setup.py`](./kotlin-error-handling/scripts/setup.py) copies the files, replaces the package name and adds imports across layers
- `common` holds utilities used from every layer; without a shared module they go to domain. A project without separate layers can put everything in one place
- Running setup a second time changes nothing. Files edited by hand are not overwritten without `--force`

## Requirements and limitations

- The exception mapping ships a Ktor 3 example. For another HTTP client, the AI rewrites only the TODOs the script reports
- Registration with DI differs a lot between DI frameworks, so no template is bundled. The AI registers `HandleError` and `HandleWarning` the same way the project already writes its DI code
- CI ([`.github/workflows/kotlin-error-handling-check.yml`](../.github/workflows/kotlin-error-handling-check.yml)) checks that the base code placed into 5 Kotlin/JVM modules compiles with Kotlin 2.5.0, Ktor 3.6.3 and Compose runtime 1.13.1. Behavior on real Android and iOS devices is not verified

## Migrating from the old rule

The content of the old rule [`kmp-error-handling`](../rules/kmp-error-handling.md) (Archived) moved into the rule that this skill's setup installs.
In a project that had the rule installed, delete `.claude/rules/kmp-error-handling.md` and `docs/error-handling/`, then run setup.
If the base code already lives in your project, setup finds it and stops. In that case, choose whether to keep using the existing base code.
