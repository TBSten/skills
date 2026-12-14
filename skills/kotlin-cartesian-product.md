# kotlin-cartesian-product

[日本語](./kotlin-cartesian-product.ja.md)

A Claude Code skill that makes a type-safe `cartesianProduct(...)` (the cartesian product, every combination) available in a Kotlin / Kotlin Multiplatform module.
The functions are not written by hand: a Gradle script plugin generates the overloads for 2 to N arguments on every build.

## Quick Start

### 1. Install the skill:

```bash
gh skill install tbsten/skills kotlin-cartesian-product
```

### 2. Ask your AI agent:

```
Make a cartesianProduct(sequenceA, sequenceB) that builds every combination available in the shared module.
```

The skill infers the module and package, confirms them, and sets up Gradle with its bundled setup script.

## Usage

The skill triggers on requests like these.

- "Make cartesianProduct available"
- "I want every combination of several lists, type-safe"
- "Stop building the cartesian product with nested for loops"
- "Generate cartesianProduct per arity, the same way as the tuple skill"

It confirms these four settings.

| Setting | Default |
|---|---|
| Target module | Inferred from the project (KMP gets it in `commonMain`) |
| Package | Inferred from the module's existing packages |
| How many Sequences / Iterables the largest overload takes | 6 (2 to 20) |
| Tuple-returning overloads (4 or more arguments) | Used when the module has [kotlin-tuple](./kotlin-tuple.md)'s Tuple |

## Generated Functions

For each arity from 2 to the maximum, the following overloads are generated. The parameter names are `first`, `second`, ..., matching kotlin-tuple.

| Input | With `transform` | Without `transform` |
|---|---|---|
| `Sequence` | Lazy `Sequence<R>` | `Sequence` of `Pair` / `Triple`. 4 or more only when kotlin-tuple's `TupleN` exists |
| `Iterable` | `List<R>` | Same as above, as a `List` |

```kotlin
import com.example.util.cartesianProduct

// shape each combination with transform
val labels = cartesianProduct(sequenceOf(1, 2), sequenceOf("a", "b")) { n, s -> "$n$s" }
labels.toList() // [1a, 1b, 2a, 2b]

// without transform you get Pair / Triple
val pairs: List<Pair<Int, String>> = cartesianProduct(listOf(1, 2), listOf("a"))

// lazy, so the first Sequence can even be infinite
cartesianProduct(generateSequence(0) { it + 1 }, sequenceOf("a", "b")) { n, s -> "$n$s" }.take(3)

// in a module with kotlin-tuple's Tuple, 4 or more arguments return a Tuple
val tuples: List<Tuple4<Int, String, Boolean, Char>> =
    cartesianProduct(listOf(1, 2), listOf("a"), listOf(true), listOf('x', 'y'))
```

Combinations come in lexicographic order (the last argument varies fastest).

## What the Skill Adds

| File | Content |
|---|---|
| `gradle/cartesian-product.gradle.kts` | Gradle script plugin that registers the `generateCartesianProduct` task. A copy of the skill's [`assets/cartesian-product.gradle.kts`](./kotlin-cartesian-product/assets/cartesian-product.gradle.kts) |
| End of `<module>/build.gradle.kts` | A block that sets the package, max arity and Tuple package, applies the script plugin, and adds the output to the source set |
| `<module>/build/generated/cartesianProduct/kotlin/.../CartesianProduct.kt` | Generated on every build. Not committed |

The settings block is wrapped in marker comments. To change a setting, run the skill's setup script again with the new values (the same values change nothing).

## Requirements and Known Limitations

- Verified with Kotlin/JVM and Kotlin Multiplatform modules using the Kotlin DSL (`build.gradle.kts`). Android-only modules and the Groovy DSL are not supported
- Verified with Gradle 9.9.3 and Kotlin 2.5.0, including with the configuration cache and `allWarningsAsErrors` enabled
- KMP was built and tested on the jvm target. The generated code is plain Kotlin in `commonMain`
- When you pass `Sequence`s, every argument except the first is iterated many times. A Sequence that can be iterated only once (`constrainOnce()`) throws
- The IDE completes the functions after a Gradle sync followed by one build
- CI (`.github/workflows/kotlin-cartesian-product-check.yml`) runs the verification on the project in `scripts/kotlin-cartesian-product/check/`
