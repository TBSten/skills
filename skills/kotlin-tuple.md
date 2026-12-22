# Kotlin Tuple Skill

[日本語](./kotlin-tuple.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that generates type-safe Tuple utilities for Kotlin / Kotlin Multiplatform projects.
It generates `tupleOf()`, an `awaitAll()` that keeps each element's type, and more, with a Gradle task.

## Install

```bash
gh skill install tbsten/skills kotlin-tuple
```

## Usage

Ask your AI agent:

```
Add type-safe Tuple utilities to this project with default settings.
```

Requests like these also trigger the skill:

- "I want a type-safe awaitAll"
- "Keep one failure in parallel work from cancelling the others"
- "Null-check several nullable values at once"

## What happens

The skill looks at the project structure and confirms the maximum Tuple size (N), the target module, which optional files to generate, and when to generate.
No code is written by hand. The skill places a Gradle script plugin, and its `generateTuple` task generates the code.

```kotlin
import com.example.tuple.*

// Create a Tuple with tupleOf() and destructure it
val (id, label, enabled) = tupleOf(1, "a", true)

// Unlike kotlinx.coroutines.awaitAll, it keeps each element's type
coroutineScope {
    val (name, age, active) = awaitAll(
        async { fetchName() },    // Deferred<String>
        async { fetchAge() },     // Deferred<Int>
        async { fetchActive() },  // Deferred<Boolean>
    )
}
```

### Generated files

Up to 8 files are generated. Each link points to an example of the generated output.

| File | Content | Required |
|---|---|---|
| [`Tuple.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/Tuple.kt) | Tuple0 through TupleN data classes | Required |
| [`TupleFactory.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleFactory.kt) | `tupleOf()` factory functions (0 to N args) | Required |
| [`TupleToList.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleToList.kt) | `toList()` extension functions | Optional |
| [`AbstractTupleSerializer.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AbstractTupleSerializer.kt) + [`TupleSerializer.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleSerializer.kt) | `KSerializer` implementations for kotlinx.serialization. Not generated for `Tuple2` (= `Pair`) and `Tuple3` (= `Triple`), which have built-in serializers | Optional |
| [`AwaitAll.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AwaitAll.kt) | Type-safe `awaitAll()` (1 to N Deferreds) | Optional |
| [`AwaitAllCatching.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AwaitAllCatching.kt) | `awaitAllCatching()` returning a Tuple of `Result`s; a failure does not take down the others | Optional |
| [`TupleResult.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/TupleResult.kt) | `allSuccessOrNull()` / `allSuccessOrFailure()` for Tuples of `Result` | Optional |
| [`AllNotNullOrNull.kt`](./kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple/AllNotNullOrNull.kt) | `allNotNullOrNull()`, returning the Tuple when every element is non-null and `null` otherwise | Optional |

### When code is generated

| | Manual (default) | Automatic |
|---|---|---|
| When it runs | Only when you run `./gradlew :<module>:generateTuple` | On every compile (the task runs before compilation) |
| Output | `src/<source set>/kotlin/<package>/` | `build/generated/kotlinTuple/kotlin/<package>/` |
| Committed | Yes | No |
| Good for | Reviewing the generated code, keeping builds light | Not having to rerun the task after changing settings |

Manual is the default because the output shows up as ordinary source and the build stays untouched.
With manual generation, rerun the task after you change the maximum size or the parts.

The skill places two things in your project:

- `gradle/kotlin-tuple.gradle.kts` — the Gradle script plugin that registers `generateTuple` (a copy of [`assets/kotlin-tuple.gradle.kts`](./kotlin-tuple/assets/kotlin-tuple.gradle.kts))
- the end of `<module>/build.gradle.kts` — a block that sets the package, maximum size, parts and timing, and applies the script plugin. Rerunning the skill's setup script rewrites it

## Requirements and limitations

- Supported: Kotlin/JVM and Kotlin Multiplatform modules written with the Kotlin DSL. Verified with Gradle 9.9.3 and Kotlin 2.5.0 (configuration cache on)
- Android-only modules and the Groovy DSL are not supported
