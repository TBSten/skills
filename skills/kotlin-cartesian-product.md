# kotlin-cartesian-product

[日本語](./kotlin-cartesian-product.ja.md)

A Claude Code skill that makes a type-safe `cartesianProduct(...)` (the cartesian product, every combination) available in a Kotlin / Kotlin Multiplatform module.
The functions are not written by hand. A task in a Gradle script plugin generates the overloads for 2 to N arguments.

## Install

```bash
gh skill install tbsten/skills kotlin-cartesian-product
```

## Usage

Ask your AI agent like this:

```
Make a cartesianProduct(sequenceA, sequenceB) that builds every combination available in the shared module.
```

Requests such as "I want every combination of several lists, type-safe" or "Stop building the cartesian product with nested for loops" work too.
The skill infers these five settings, confirms them with you, and sets up Gradle with its bundled setup script.

| Setting | Default |
|---|---|
| Target module | Inferred from the project (KMP gets it in `commonMain`) |
| Package | Inferred from the module's existing packages |
| How many Sequences / Iterables the largest overload takes | 6 (2 to 20) |
| When to generate | On demand (only when the Gradle task is run). Can be switched to generating on every compile |
| Tuple-returning overloads (4 or more arguments) | Used when the module has [kotlin-tuple](./kotlin-tuple.md)'s Tuple |

After the setup you can write the following. Combinations come in lexicographic order (the last argument varies fastest).

```kotlin
import com.example.util.cartesianProduct

// shape each combination with combine
val labels = cartesianProduct(sequenceOf(1, 2), sequenceOf("a", "b")) { n, s -> "$n$s" }
labels.toList() // [1a, 1b, 2a, 2b]

// without combine you get Pair / Triple
val pairs: List<Pair<Int, String>> = cartesianProduct(listOf(1, 2), listOf("a"))

// lazy, so the first Sequence can even be infinite
cartesianProduct(generateSequence(0) { it + 1 }, sequenceOf("a", "b")) { n, s -> "$n$s" }.take(3)

// in a module with kotlin-tuple's Tuple, 4 or more arguments return a Tuple
val tuples: List<Tuple4<Int, String, Boolean, Char>> =
    cartesianProduct(listOf(1, 2), listOf("a"), listOf(true), listOf('x', 'y'))
```

## What Gets Generated

### Generated Functions

For each number of arguments from 2 to the maximum, the following overloads are generated.

| Input | With `combine` | Without `combine` |
|---|---|---|
| `Sequence` | Lazy `Sequence<R>` | `Sequence` of `Pair` / `Triple`. 4 or more only when kotlin-tuple's `TupleN` exists |
| `Iterable` | `List<R>` | `List` of `Pair` / `Triple` (`TupleN` for 4 or more). Same condition as `Sequence` |

<details>
<summary>Code generated for 2 Sequences</summary>

```kotlin
/**
 * Returns the cartesian product of [sequence1], [sequence2] as a lazy [Sequence],
 * combining each combination with [combine].
 *
 * Combinations are emitted in lexicographic order: the last argument varies fastest.
 * Each argument except [sequence1] is iterated once per combination of the preceding ones,
 * so it must be re-iterable (a constrained-once sequence throws).
 */
fun <A1, A2, R> cartesianProduct(
    sequence1: Sequence<A1>,
    sequence2: Sequence<A2>,
    combine: (A1, A2) -> R,
): Sequence<R> = sequence {
    for (a1 in sequence1) {
        for (a2 in sequence2) {
            yield(combine(a1, a2))
        }
    }
}

/**
 * Returns the cartesian product of [sequence1], [sequence2] as a lazy [Sequence] of [Pair].
 *
 * See the overload with `combine` for the iteration order.
 */
fun <A1, A2> cartesianProduct(
    sequence1: Sequence<A1>,
    sequence2: Sequence<A2>,
): Sequence<Pair<A1, A2>> = cartesianProduct(sequence1, sequence2) { a1, a2 -> Pair(a1, a2) }
```

</details>

### When and Where Code Is Generated

| | On demand (default) | On every compile |
|---|---|---|
| Generated when | You run `./gradlew :<module>:generateCartesianProduct` | Every compile (the task runs before compilation) |
| Output | `src/<source set>/kotlin/<package>/CartesianProduct.kt` | `build/generated/cartesianProduct/kotlin/<package>/CartesianProduct.kt` |
| Committed | Yes | No |
| Good for | Reviewing the generated code, keeping builds light | Not having to rerun the task every time the settings change |

Besides the generated code, the skill adds these two things to the project.

- `gradle/cartesian-product.gradle.kts` — the Gradle script plugin that registers the task. A copy of the skill's [`assets/cartesian-product.gradle.kts`](./kotlin-cartesian-product/assets/cartesian-product.gradle.kts)
- A settings block at the end of `<module>/build.gradle.kts` — wrapped in marker comments. To change a setting, run the skill's setup script again with the new values

In on-demand mode, rerun the task after changing a setting such as the max arity.

## Requirements and Known Limitations

- Verified with Kotlin/JVM and Kotlin Multiplatform modules using the Kotlin DSL (`build.gradle.kts`). Android-only modules and the Groovy DSL are not supported
- Verified with Gradle 9.9.3 and Kotlin 2.5.0, including with the configuration cache and `allWarningsAsErrors` enabled. KMP was built and tested on the jvm target
- When you pass `Sequence`s, every argument except the first is iterated many times. Passing a Sequence that can be iterated only once (`constrainOnce()`) as any argument but the first throws an exception
- On every compile mode, the IDE completes the functions after a Gradle sync followed by one build
