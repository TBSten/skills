# kotlin-cartesian-product

[日本語](./kotlin-cartesian-product.ja.md)

A Claude Code skill that makes a type-safe `cartesianProduct(...)` (the cartesian product, every combination) available in a Kotlin / Kotlin Multiplatform module.
The functions are not written by hand. A task in a Gradle script plugin generates the overloads for 2 to N arguments.

## Quick Start

### 1. Install the skill:

```bash
gh skill install tbsten/skills kotlin-cartesian-product
```

### 2. Ask your AI agent:

```
Make a cartesianProduct(sequenceA, sequenceB) that builds every combination available in the shared module.
```

The skill infers the module and package, confirms them with you, and sets up Gradle with its bundled setup script.

## Usage

The skill triggers on requests like these.

- "Make cartesianProduct available"
- "I want every combination of several lists, type-safe"
- "Stop building the cartesian product with nested for loops"
- "Generate cartesianProduct per arity, the same way as the tuple skill"

It confirms these five settings.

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

## Generated Functions

For each number of arguments from 2 to the maximum, the following overloads are generated. The parameters are `sequence1`, `sequence2`, ... (`iterable1`, ... for the Iterable version), and in the version with `combine`, the last parameter is `combine`.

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

<details>
<summary>Code generated for 3 Iterables</summary>

```kotlin
/**
 * Returns the cartesian product of [iterable1], [iterable2], [iterable3] as a [List],
 * combining each combination with [combine].
 *
 * Combinations are emitted in lexicographic order: the last argument varies fastest.
 * Each argument except [iterable1] is iterated once per combination of the preceding ones.
 */
fun <A1, A2, A3, R> cartesianProduct(
    iterable1: Iterable<A1>,
    iterable2: Iterable<A2>,
    iterable3: Iterable<A3>,
    combine: (A1, A2, A3) -> R,
): List<R> = buildList {
    for (a1 in iterable1) {
        for (a2 in iterable2) {
            for (a3 in iterable3) {
                add(combine(a1, a2, a3))
            }
        }
    }
}

/**
 * Returns the cartesian product of [iterable1], [iterable2], [iterable3] as a [List] of [Triple].
 *
 * See the overload with `combine` for the iteration order.
 */
fun <A1, A2, A3> cartesianProduct(
    iterable1: Iterable<A1>,
    iterable2: Iterable<A2>,
    iterable3: Iterable<A3>,
): List<Triple<A1, A2, A3>> = cartesianProduct(iterable1, iterable2, iterable3) { a1, a2, a3 -> Triple(a1, a2, a3) }
```

</details>

<details>
<summary>Code generated for 4 Sequences without combine, when kotlin-tuple's Tuple exists</summary>

```kotlin
import com.example.tuple.Tuple4

/**
 * Returns the cartesian product of [sequence1], [sequence2], [sequence3], [sequence4] as a lazy [Sequence] of [Tuple4].
 *
 * See the overload with `combine` for the iteration order.
 */
fun <A1, A2, A3, A4> cartesianProduct(
    sequence1: Sequence<A1>,
    sequence2: Sequence<A2>,
    sequence3: Sequence<A3>,
    sequence4: Sequence<A4>,
): Sequence<Tuple4<A1, A2, A3, A4>> = cartesianProduct(sequence1, sequence2, sequence3, sequence4) { a1, a2, a3, a4 -> Tuple4(a1, a2, a3, a4) }
```

</details>

## When Code Is Generated

| | On demand (default) | On every compile |
|---|---|---|
| Generated when | You run `./gradlew :<module>:generateCartesianProduct` | Every compile (the task runs before compilation) |
| Output | `src/<source set>/kotlin/<package>/CartesianProduct.kt` | `build/generated/cartesianProduct/kotlin/<package>/CartesianProduct.kt` |
| Committed | Yes | No |
| Good for | Reviewing the generated code, keeping builds light | Not having to rerun the task every time the settings change |

On demand is the default because the generated code shows up as normal source and the build pipeline stays untouched.
In this mode, rerun the task after changing a setting such as the max arity.

## What the Skill Adds

| File | Content |
|---|---|
| `gradle/cartesian-product.gradle.kts` | Gradle script plugin that registers the `generateCartesianProduct` task. A copy of the skill's [`assets/cartesian-product.gradle.kts`](./kotlin-cartesian-product/assets/cartesian-product.gradle.kts) |
| End of `<module>/build.gradle.kts` | A block that sets the package, max arity, Tuple package and when to generate, then applies the script plugin. On every compile mode it also adds the output to the source set |
| `CartesianProduct.kt` | The generated code. Where it goes is in the table in "When Code Is Generated" |

The settings block is wrapped in marker comments. To change a setting, run the skill's setup script again with the new values (the same values change nothing).

## Requirements and Known Limitations

- Verified with Kotlin/JVM and Kotlin Multiplatform modules using the Kotlin DSL (`build.gradle.kts`). Android-only modules and the Groovy DSL are not supported
- Verified with Gradle 9.9.3 and Kotlin 2.5.0, including with the configuration cache and `allWarningsAsErrors` enabled
- KMP was built and tested on the jvm target. The generated code is plain Kotlin in `commonMain`
- When you pass `Sequence`s, every argument except the first is iterated many times. Passing a Sequence that can be iterated only once (`constrainOnce()`) as any argument but the first throws an exception
- On every compile mode, the IDE completes the functions after a Gradle sync followed by one build
- CI ([`.github/workflows/kotlin-cartesian-product-check.yml`](../.github/workflows/kotlin-cartesian-product-check.yml)) runs the verification on the project in [`scripts/kotlin-cartesian-product/check/`](../scripts/kotlin-cartesian-product/check/)
