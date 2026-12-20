---
name: kotlin-cartesian-product
description: >
  Sets up type-safe cartesianProduct(...) functions for Kotlin / Kotlin Multiplatform modules by installing a Gradle script plugin
  whose task generates the overloads for 2..N Sequences or Iterables (cartesianProduct(a, b, c) with a combine lambda,
  or Pair / Triple / kotlin-tuple's TupleN without one), on demand by default or on every compile if wanted.
  Use when requested: "add cartesianProduct", "cartesian product of sequences", "直積", "全組み合わせを列挙したい",
  "nested for loops over several lists", "cartesianProduct(sequence, sequence) みたいなのを使いたい",
  "type-safe combinations of multiple lists".
metadata:
  status: Experimental
  group: Kotlin / Android アプリ開発
  dev-kotlin-android-app: on-demand
---

# Kotlin cartesianProduct Setup Skill

Adds `cartesianProduct(...)` to a Kotlin/JVM or Kotlin Multiplatform module. The code is not written by hand:
the bundled script installs a Gradle script plugin (`gradle/cartesian-product.gradle.kts`) whose
`generateCartesianProduct` task writes the overloads.

Generated API for each arity n = 2..max (parameters `sequence1`, `sequence2`, ... / `iterable1`, ... and a trailing `combine` lambda):

| Input | With `combine` | Without `combine` |
|---|---|---|
| `Sequence` | lazy `Sequence<R>` | `Sequence<Pair>` / `Sequence<Triple>`; `TupleN` for n ≥ 4 only when kotlin-tuple's Tuple exists |
| `Iterable` | `List<R>` | same as above, as `List` |

## Usage

Decide these from the project, and confirm them with the user in **one message** (skip the confirmation when the user already said them or said "default"):

1. **Target module** — the Kotlin/JVM or KMP module that should get `cartesianProduct`. KMP gets it in `commonMain`
2. **Package** — infer from the module's existing packages (e.g. `com.example.util`)
3. **Max arity** — how many Sequences / Iterables the largest overload takes (2..20, default 6)
4. **When to generate** (default: on demand)
   - On demand (default): the code is written into `src/<sourceSet>/kotlin/<package>/CartesianProduct.kt` only when `generateCartesianProduct` is run, and committed. Rerun the task after changing the settings
   - On every compile (`--auto-generate`): written into `build/generated/` before each compile, not committed. Pick this only when the user asks for it
5. **Tuple-returning overloads (n ≥ 4)** — available only when the module has kotlin-tuple's `TupleN` classes. If the user wants them but the module has none, offer the `kotlin-tuple` skill first (`gh skill install tbsten/skills kotlin-tuple`), then run this setup

Verified module types: Kotlin/JVM and Kotlin Multiplatform (jvm target), Kotlin DSL only. For an Android-only module or a Groovy `build.gradle`, tell the user it is not supported yet instead of improvising.

## Steps

**Run the scripts as-is. Do NOT read, modify, or reimplement them, and do NOT write `cartesianProduct` by hand.**

1. Run the setup script (`${CLAUDE_SKILL_DIR}` is the directory of this SKILL.md):
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/setup.py" \
     --module-dir <MODULE_DIR> \
     --package <PACKAGE> \
     --max <N>
   ```
   - `--tuple-package` defaults to `auto` (uses kotlin-tuple's Tuple if the module has exactly one Tuple package). Pass `none` to skip Tuple overloads, or a package name to use a Tuple that lives in a dependency module
   - `--source-set` defaults to `auto` (`commonMain` for KMP, `main` for JVM). Pass it only when the script asks (plugins applied through a convention plugin)
   - It is idempotent: rerun with new values to change the settings. It rewrites only its own marked block at the end of `build.gradle.kts`
   - Add `--auto-generate` only when the user chose generation on every compile
   - For several modules, run it once per module (they share the one `gradle/cartesian-product.gradle.kts`)

2. Handle the result (the last stdout line is JSON):

   | Exit | `status` / `reason` | What to do |
   |---|---|---|
   | 0 | `ok` | Continue. If `existingFunctions` is not empty, the module already has a hand-written `cartesianProduct`: tell the user the paths and that same-signature calls may become ambiguous (suggest removing them or using a different package) |
   | 3 | `multiple-tuple-packages` | Ask which package in `tuples` to use, rerun with `--tuple-package <pkg>` (or `none`) |
   | 3 | `max-exceeds-tuple` | The Tuple only goes up to `tupleMax`. Ask: lower `--max` to `tupleMax`, regenerate Tuple with a larger max via kotlin-tuple, or `--tuple-package none` |
   | 1 | — | Follow the `FIX:` line on stderr |

3. Generate and compile:
   - On demand (default): run `./gradlew <generateTask>` (`generateTask` from the JSON) first, then compile
   - `--auto-generate`: just compile; the task runs before compilation
   - JVM: `./gradlew :<module>:compileKotlin`. KMP: `./gradlew :<module>:compileKotlinJvm` (or the compile task of a target the project has)
   - On failure, show the error to the user; do not edit the generated file or the script plugin

4. Report in this shape:
   ```
   ## cartesianProduct をセットアップしました

   - モジュール: `<module>` (source set: `<sourceSet>`)
   - package: `<package>` / 最大 <max> 個
   - Tuple を返す overload: <tuplePackage or なし (Pair / Triple まで)>
   - 置いたファイル: `gradle/cartesian-product.gradle.kts` (script plugin)、`<module>/build.gradle.kts` の末尾に設定ブロック
   - 生成: <手動 — `./gradlew <generateTask>` で `<generatedFile>` を作り直す。コミットする / 自動 — compile のたびに `<generatedFile>` を生成。コミットしない>
   - 既存の cartesianProduct: <なし / existingFunctions のパス — 呼び出しが曖昧になり得るので削除か別 package を検討>
   - ビルド: SUCCESS / FAILED

   使い方: cartesianProduct(sequenceOf(1, 2), sequenceOf("a", "b")) { n, s -> "$n$s" }
   ```
   Mention that a `Sequence` argument other than the first must be re-iterable. With `--auto-generate`, also mention that the IDE sees the functions after a Gradle sync + build.
