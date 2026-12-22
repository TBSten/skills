# Kotlin Tuple Skill

[日本語](./kotlin-tuple.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that generates type-safe Tuple utilities for Kotlin and Kotlin Multiplatform projects.

## Quick Start

### 1. Install the skill:

```bash
gh skill install tbsten/skills kotlin-tuple
```

### 2. Ask your AI agent:

```
Add type-safe Tuple utilities to this project with default settings.
```

That's it! The skill will detect your project structure, confirm settings, and generate all Tuple files.

## Features

This skill auto-generates up to 8 files:

| File | Description | Required |
|---|---|---|
| [`Tuple.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/Tuple.kt) | Data class definitions for Tuple0–TupleN | Required |
| [`TupleFactory.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleFactory.kt) | `tupleOf()` factory functions (0–N arguments) | Required |
| [`TupleToList.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleToList.kt) | `toList()` extension functions | Optional |
| [`AbstractTupleSerializer.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AbstractTupleSerializer.kt) + [`TupleSerializer.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleSerializer.kt) | `KSerializer` implementations for kotlinx.serialization | Optional |
| [`AwaitAll.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AwaitAll.kt) | Type-safe `awaitAll()` for 1–N `Deferred` values | Optional |
| [`AwaitAllCatching.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AwaitAllCatching.kt) | `awaitAllCatching()` returning a Tuple of `Result` — one failure does not cancel the rest | Optional |
| [`TupleResult.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleResult.kt) | `allSuccessOrNull()` / `allSuccessOrFailure()` for a Tuple of `Result` | Optional |
| [`AllNotNullOrNull.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AllNotNullOrNull.kt) | `allNotNullOrNull()` top-level and extension functions | Optional |

Before generating, the skill confirms interactively the max Tuple size (N), the target module, the optional files to generate, and when to generate.
The code is not written by hand. The skill installs a Gradle script plugin, and its `generateTuple` task generates the code.

## Usage

After installing the skill, Claude Code will automatically activate it when you make requests like:

- "Add Tuple utilities"
- "Generate tupleOf"
- "I need a type-safe awaitAll"
- "Await multiple Deferred values with type safety"
- "Run tasks in parallel without one failure cancelling the rest"
- "I want awaitAll to return Result"
- "Check multiple nullable values for non-null at once"

The package name and output directory are inferred from your project structure, or decided by asking you.

### Tuple data classes & `tupleOf()`

```kotlin
import com.example.tuple.*

// Create tuples with tupleOf()
val empty = tupleOf()                          // Tuple0
val single = tupleOf(42)                       // Tuple1<Int>
val pair = tupleOf("hello", 3.14)              // Tuple2<String, Double> (= Pair)
val triple = tupleOf(1, "a", true)             // Tuple3<Int, String, Boolean> (= Triple)
val quad = tupleOf(1, "a", true, 3.14)         // Tuple4<Int, String, Boolean, Double>

// Destructuring
val (name, age, active) = tupleOf("Alice", 30, true)

// Access by property name
val t = tupleOf("x", 1, false, 2.0)
println(t.first)   // "x"
println(t.second)  // 1
println(t.fourth)  // 2.0
```

### `toList()`

```kotlin
import com.example.tuple.*

val list: List<Int> = tupleOf(1, 2, 3).toList()          // [1, 2, 3]
val mixed: List<Any> = tupleOf(1, "a", true).toList()    // [1, "a", true]
```

The return type is `List<Base>` where `Base` is the common supertype of all elements.

### `KSerializer` (kotlinx.serialization)

```kotlin
import com.example.tuple.*
import kotlinx.serialization.json.Json

// Tuple4 serializes as a JSON array: [1, "hello", true, 3.14]
val serializer = Tuple4Serializer(
    Int.serializer(),
    String.serializer(),
    Boolean.serializer(),
    Double.serializer(),
)
val json = Json.encodeToString(serializer, tupleOf(1, "hello", true, 3.14))
// json: [1,"hello",true,3.14]

val decoded = Json.decodeFromString(serializer, json)
// decoded: (1, hello, true, 3.14)
```

> **Note**: `Tuple2` (= `Pair`) and `Tuple3` (= `Triple`) already have built-in serializers in kotlinx.serialization, so no custom serializer is provided for them.

### `awaitAll()` (type-safe)

```kotlin
import com.example.tuple.*
import kotlinx.coroutines.*

coroutineScope {
    val (name, age, active) = awaitAll(
        async { fetchName() },    // Deferred<String>
        async { fetchAge() },     // Deferred<Int>
        async { fetchActive() },  // Deferred<Boolean>
    )
    // name: String, age: Int, active: Boolean
}
```

Unlike `kotlinx.coroutines.awaitAll` which returns `List<T>` (requiring a common type), these overloads preserve each element's distinct type by returning a Tuple.

Every overload also has a Tuple receiver form:

```kotlin
coroutineScope {
    val (name, age, active) = tupleOf(
        async { fetchName() },
        async { fetchAge() },
        async { fetchActive() },
    ).awaitAll()
}
```

### `awaitAllCatching()` (partial failures stay isolated)

```kotlin
import com.example.tuple.*

val (name, age) = awaitAllCatching(
    { fetchName() },  // Result<String>
    { fetchAge() },   // Result<Int>
)
name.onFailure { log(it) }
val resolvedAge = age.getOrDefault(0)
```

`awaitAll` is fail-fast: when one `Deferred` fails, structured concurrency cancels the surrounding
scope and the exception is rethrown. `awaitAllCatching` takes `suspend () -> T` blocks instead of `Deferred` values and
starts the coroutines itself, so each outcome is captured in its own `Result` and a failing block
never cancels its siblings. `CancellationException` is always rethrown, so cancelling the
surrounding coroutine still works.

The Tuple receiver form needs `suspend {}` literals, because a bare `{ ... }` passed to `tupleOf`
would be inferred as a non-suspending function type:

```kotlin
val (name, age) = tupleOf(
    suspend { fetchName() },
    suspend { fetchAge() },
).awaitAllCatching()
```

### `allSuccessOrNull()` / `allSuccessOrFailure()`

```kotlin
import com.example.tuple.*

val results = awaitAllCatching({ fetchName() }, { fetchAge() })

val values: Tuple2<String, Int>? = results.allSuccessOrNull()
val single: Result<Tuple2<String, Int>> = results.allSuccessOrFailure()  // first failure wins
```

`allSuccessOrNull()` is the `Result` counterpart of `allNotNullOrNull()`. Unlike `getOrNull()`, a
*successful* `null` value is preserved. The whole Tuple becomes `null` only when an element has `Result.isFailure`.

### `allNotNullOrNull()`

```kotlin
import com.example.tuple.*

val name: String? = "Alice"
val age: Int? = 30

// Top-level function
val result: Tuple2<String, Int>? = allNotNullOrNull(name, age)
// result: ("Alice", 30)

// Extension function on nullable Tuple
val result2: Tuple2<String, Int>? = tupleOf(name, age).allNotNullOrNull()

// When any element is null
val missing: Tuple2<String, Int>? = allNotNullOrNull("Alice", null)
// missing: null
```

Returns a non-nullable Tuple if all elements are non-null, or `null` if any element is null.

## When Code Is Generated

| | On demand (default) | On every compile |
|---|---|---|
| Generated when | You run `./gradlew :<module>:generateTuple` | Every compile (the task runs before compilation) |
| Output | `src/<source set>/kotlin/<package>/` | `build/generated/kotlinTuple/kotlin/<package>/` |
| Committed | Yes | No |
| Good for | Reviewing the generated code, keeping builds light | Not having to rerun the task after changing settings |

On demand is the default because the generated code shows up as normal source and the build pipeline stays untouched.
In this mode, rerun the task after changing a setting such as the max size or the parts.

The skill adds these two things. Running the skill's setup script again rewrites the settings block (the second one).

- `gradle/kotlin-tuple.gradle.kts` — Gradle script plugin that registers the `generateTuple` task (a copy of [`assets/kotlin-tuple.gradle.kts`](./kotlin-tuple/assets/kotlin-tuple.gradle.kts))
- End of `<module>/build.gradle.kts` — a block that sets the package, max size, parts and when to generate, then applies the script plugin

Verified with Kotlin/JVM and Kotlin Multiplatform modules written in the Kotlin DSL (Gradle 9.9.3, Kotlin 2.5.0, configuration cache enabled). Android-only modules and the Groovy DSL are not supported.
CI ([`.github/workflows/kotlin-tuple-check.yml`](../.github/workflows/kotlin-tuple-check.yml)) checks that the generated code is byte-identical to [`example/`](./kotlin-tuple/example/).

## Repository

This skill is part of [TBSten/skills](https://github.com/TBSten/skills).

```
skills/kotlin-tuple/
└── SKILL.md          ← Only this directory is installed by `gh skill install`
```

Files that exist only in the repository, such as `kotlin-tuple.md`, are not installed with the skill.
