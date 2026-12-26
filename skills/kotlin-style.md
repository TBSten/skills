# kotlin-style

[日本語](./kotlin-style.ja.md)

A Claude Code skill that reviews Kotlin / Compose code against TBSten's Kotlin style.
A bundled Python script finds the violations a machine can decide, and the AI reads the style guide for the ones that need types or intent.
It can also find which of the things a project should have (such as the `PreviewRoot` kit, which lets you operate Compose previews) are missing, and add them.

## Installation

```sh
gh skill install tbsten/skills kotlin-style
```

Requirements: `python3` (3.9 or later, standard library only), and `git` to review a diff

## Usage

```text
Review the Kotlin in this PR against TBSten's style
```

```text
Check how the Kotlin under ui/home/ is written
```

```text
Show the setup report of this project
```

```text
Add PreviewRoot to this project
```

Without a target, it reviews the uncommitted changes, or the diff against the base branch. When it reviews a diff, it only points at the lines that were added or changed.

## What it does

1. Decides the target (files, directories, or a diff)
2. Runs [`scripts/check_style.py`](./kotlin-style/scripts/check_style.py) to collect the violations a machine can decide and the candidates that need a check, and receives the rules that apply to the target code
3. Confirms the candidates by looking at types and call targets, and reads the code against the rules it received
4. Reports a table per file: line, rule ID, finding, and how to fix it

It only changes code when the user asks for it.

## The style

The rules live in [`kotlin-style/references/rules/`](./kotlin-style/references/rules/), one file per rule. Each rule has a `category` in its frontmatter, and `python3 scripts/check_style.py --list-rules` prints them grouped by category.

### Naming

| Rule ID | What it says | Detected by |
|---|---|---|
| `const-pascal-case` | Name `const val` in PascalCase (`MaxRetryCount`) | script |
| `consistent-terms` | Use one word per meaning, and do not reuse a word for two unrelated things | review |
| `conditional-transform-if` | Name conditional transform extensions after the standard function plus `If` (`mapIf`) | review |
| `coroutine-scope-name` | Do not name a `CoroutineScope` `scope`; use `coroutineScope` or a role name (`applicationScope`) | script |
| `extension-file-name` | Name extension files `XxxExt.kt`, never `Extension` | script |
| `no-redundant-suffix` | No redundant suffixes such as `XxxValue` or `XxxIfNeeded` | script (candidate) |

### Null and types

| Rule ID | What it says | Detected by |
|---|---|---|
| `no-unsafe-cast` | Do not use `as`; use `as? ?: throw <dedicated exception>` | script |
| `no-not-null-assertion` | Do not use `!!` | script |
| `no-pair-triple` | Do not pass several values as `Pair` / `Triple` | script |
| `prefer-sealed-interface` | Write a closed set of kinds as a `sealed interface` with `data object`s | review |
| `state-as-sealed-interface` | Represent state with a `sealed interface`, not a combination of nulls and `Boolean`s | script (candidate) |
| `duration-literal` | Write time as a Duration literal (`2.seconds`) | script |
| `let-null-check` | Check null with `if`, and do not use `?.let { } ?: run { }` | script (candidate) |
| `take-if-only-for-null` | Use `takeIf` only in place of `if (cond) x else null` | script (candidate) |

### Conditions and branching

| Rule ID | What it says | Detected by |
|---|---|---|
| `and-only-condition` | Shape compound conditions so they read with `&&` | script (candidate) |
| `less-than-only` | Use only `<` and `<=`, ordered as on a number line | script |
| `positive-condition` | Avoid negated conditions (`!x`); write them in positive form | script |
| `no-else-on-sealed-when` | No `else` in a `when` over a sealed type or enum | script (candidate) |
| `when-for-closed-types` | Branch on an enum / sealed type with `when`, not `if` | script (candidate) |
| `prefer-function-over-sealed-dispatch` | Use a function instead of a sealed type when the `when` exhaustiveness is not used | script (candidate) |
| `early-return` | Leave early with `?: return` / `?: throw` | review |
| `no-deep-if-nesting` | Do not nest `if` 3 or more levels deep in one function | script |
| `prefer-in-set-of` | Write `x in setOf(a, b)` instead of comparing the same value with `==` and `\|\|` | script |

### Exceptions and errors

| Rule ID | What it says | Detected by |
|---|---|---|
| `no-std-precondition` | Do not use the standard `check` / `require` / `error`. A `require` the project defines inside a scope is fine | script |
| `dedicated-exception` | Library exceptions get their own class and take no message argument | review (library) |
| `runcatching-rethrow-fatal` | `runCatching` rethrows fatal exceptions | review |
| `no-crashing-collection-api` | Avoid APIs that can crash such as `first()`; use `find { }?.let { }` | script |
| `invoke-on-completion-callbacks` | Do not branch on success / failure inside `invokeOnCompletion { }`; pass `onSuccess` / `onCancel` / `onFailure` as named arguments | script |

### Functions and API shape

| Rule ID | What it says | Detected by |
|---|---|---|
| `named-arguments` | Use named arguments by default; when in doubt, name them | review |
| `expression-body` | A function that fits in one expression uses an expression body | review |
| `extract-private-functions` | Move long steps into `private fun`s; split `onCreate` into `setupXxx()` | script (candidate) |
| `top-level-and-extension-functions` | Write logic as top-level and extension functions | review |
| `prefer-function-reference` | A lambda that only passes its value on becomes a function reference (`map(::toEntity)`) | script |
| `operator-plus-minus` | Extensions that can be plus / minus are `operator fun`s | review |
| `no-explicit-invoke` | Call a UseCase as `useCase(arg = x)`, without `.invoke()` | script (candidate) |
| `usecase-fun-interface` | A one-method UseCase is a `fun interface`; its mock is a SAM value | script (candidate) |
| `no-callback-default` | Do not give callbacks a default value. Callers state "do nothing" explicitly | script |
| `minimal-visibility` | Keep visibility as narrow as truly needed; doubt constructors most | script (candidate) |
| `context-parameters` | Pass dependencies that travel through many calls as context parameters | review |

### Comments and KDoc

| Rule ID | What it says | Detected by |
|---|---|---|
| `comment-why-only` | Comments say why (workarounds, early returns, unusual APIs, init order, branches that do nothing) | review |
| `kdoc-writing` | Document each method in its own KDoc, avoid text that goes stale, fix it on rename, draw diagrams in `txt` blocks | review |
| `kdoc-public` | Public declarations get KDoc with an `## Example` | review (library) |
| `empty-lambda-reason` | Give an empty lambda a comment that says why it does nothing (`no-op` alone is not enough) | script |
| `ja-ascii-space` | Put a half-width space between Japanese and ASCII letters / digits in comments and strings | script |

### Formatting and files

| Rule ID | What it says | Detected by |
|---|---|---|
| `one-argument-per-line` | With 2 or more arguments / parameters, put one per line | script |
| `no-star-import` | Do not use star imports | script |
| `final-newline` | End every file with a newline | script |
| `file-long` / `file-too-long` | Consider splitting at 300 lines, split at 500 | script |
| `no-newline-concat` | Write multi-line strings with `trimIndent()` or `buildString` | script |

### Project and maintenance

| Rule ID | What it says | Detected by |
|---|---|---|
| `all-warnings-as-errors` | Strongly recommend `allWarningsAsErrors = true` in the build | script |
| `android-config-object` | Move settings that change every few years (`minSdk`, `targetSdk`, ...) into an `AndroidConfig`-like object | script |
| `ktlint-editorconfig` | Leave formatting to ktlint and `.editorconfig`, and suggest the missing settings | review |
| `no-println` | Do not leave `println`; log through the app's own logger interface | script |
| `unused-after-change` | After removing or changing a call or reference, check for declarations it left unused (with `--diff`) | script (candidate) |

### Compose

| Rule ID | What it says | Detected by |
|---|---|---|
| `launched-effect-without-suspend` | Do not use `LaunchedEffect` when nothing in it suspends | script (candidate) |
| `common-composable-params` | Do not expose unused parameters on a shared Composable; share only the layout | review |
| `preview-root` | Write previews as `= PreviewRoot { }`, do not wrap the theme again inside, and expose values to interactive preview with `stringParameter` and friends | script, review |
| `named-preview-parameter-provider` | Extend `NamedPreviewParameterProvider` / `NamedCollectionPreviewParameterProvider` instead of implementing `PreviewParameterProvider` directly | script (candidate) |
| `theme-semantic-grouping` | Group the theme by design meaning, not as a bag of constants | review |

### Tests

| Rule ID | What it says | Detected by |
|---|---|---|
| `kotest-free-spec` | Tests use kotest FreeSpec, with names that say what they guarantee | review |

"script (candidate)" marks rules that cannot be decided without types or call targets. The script reports them as candidates, and the AI confirms them before reporting.
For example, an `else` is only a violation when the subject of the `when` is a sealed type or an enum.

## Setup report

Lists, as an HTML page, the things a project should have and does not have yet.
Pick what you want on the page and press the copy button, and you get a request you can hand to the AI as is.

```text
Show the setup report of this project
```

1. `scripts/setup_report.py report` inspects the project and writes the HTML report
2. On the report, choose add, later or not needed for each item, and copy the prompt
3. Hand the copied prompt to the AI, and it adds what you chose. Items marked as not needed are no longer counted as missing

| Item | Counted as missing when |
|---|---|
| `preview-root` | The `PreviewRoot` kit is absent, its tier is too low for the parameter types in use, or it differs from the bundled kit |
| `all-warnings-as-errors` | No build file sets `allWarningsAsErrors = true` |
| `ktlint-editorconfig` | `.editorconfig` lacks the settings for Kotlin |
| `android-config-object` | SDK or JVM versions are written directly in build files |
| `kotest` | Neither the build files nor the version catalog has a kotest dependency |

A review tells you too. When a project that has never been given a report lacks something, the review ends with one sentence about it.
It tells you again when the skill is updated and the items or the bundled kit change.

The version of the skill that produced the report and the items marked as not needed are kept in `.claude/kotlin-style-setup.json` in the project.

## `PreviewRoot`

A kit that lets you operate a Compose preview from the interactive preview.
Wrap a preview as `= PreviewRoot { }` and pass its arguments through `stringParameter` and the like, and a control panel appears below the preview.
Changing a value in the panel redraws the composable on the spot. A static preview is drawn with the `default` values.

```kotlin
@Preview
@Composable
private fun MyButtonPreview() = PreviewRoot {
    MyButton(
        text = stringParameter(
            default = "Click me",
            hints = listOf("Emoji" to "🎉🎉🎉"),
        ),
        enabled = booleanParameter(name = "enabled"),
        badge = stringParameter.nullable(name = "badge"),
        onClick = event(name = "onClick"),
    )
}
```

| What you want | How to write it |
|---|---|
| Change a value | `stringParameter(default = ...)`, `intParameter(default = 3, range = 0..5)`, and so on |
| Try values that tend to break the layout | `hints = listOf("name" to value)` |
| Pass to a nullable argument | `stringParameter.nullable(...)` |
| Pass to a value and `onValueChange` pair | `stringParameter.state(...)` |
| Choose the presentation | `.slider` / `.field` / `.stepper` for numbers, `.row` / `.dropdown` / `.radio` for choices |
| See that a callback was called | `event(name = "onClick")`; with arguments, `valueEvent(...)`, `valueEvent2(...)`, `valueEvent3(...)` |
| Also change a state of the preview when called | `event(name = "onDismiss") { visible = false }` |
| Pass a type that has no kind | `choiceParameter(default = ..., hints = ...)`, `enumParameter(default = ...)` |

Density, font scale, RTL, the background color, the content color and so on can be switched from the Environment section of the panel without writing anything. On Android the dark theme can be switched too.

Providers for `@PreviewParameter` are installed with it.

| What you want | How to write it |
|---|---|
| List values with names | Extend `NamedPreviewParameterProvider` and list `"name" to value` |
| List the `entries` of an enum or a List as they are | Extend `NamedCollectionPreviewParameterProvider` and pass `collection` |
| Put several providers into one | `addAll(provider = ...)` in the builder |
| Make every combination of two (three) providers | `addCombinations(first = ..., second = ...) { a, b -> ... }` in the builder |

### Setting it up

```text
Add PreviewRoot to this project
```

The `xxxParameter` kinds are grouped into tiers.
`scripts/preview_root.py scan` counts the parameter types of the composables in the project and recommends the highest tier that has a type in use.

| Tier | Types it covers |
|---|---|
| 0 (always installed) | `PreviewRoot` itself, callbacks (`event` / `valueEvent`), `choiceParameter`, Environment, `NamedPreviewParameterProvider` and its companions |
| 1 | String, Boolean, Int, Long, Float, Double, enum, List |
| 2 | Dp, TextUnit, Color, slot (`@Composable () -> Unit`), Shape, TextStyle, PaddingValues, Modifier |
| 3 | Alignment, Arrangement, TextAlign, FontWeight, ContentScale, Painter, Duration, DpSize |

`scripts/preview_root.py install` places the files, inserting the package declaration and the call of the project's theme.
The panel is built with whichever of Material 2 and Material 3 the project uses.

- Running it again with a higher tier adds only the kinds that are missing
- Files edited in the project are not overwritten
- You can also add kinds for the project's own types, and switches for the project's CompositionLocals

CI verifies the bundled kit by running UI tests on both Compose Multiplatform (desktop) and Android (Robolectric).

## How it saves context

The reviewing AI does not read every rule. The script looks at the target code and outputs the bodies of only the rules that apply.

| `detect` of the rule | What the AI gets |
|---|---|
| `script` (a machine decides the violation) | No body. The script's finding message is enough |
| `candidate` (a candidate to confirm) | The body, with how to confirm it, only when a candidate was found |
| `review` (the AI reads and decides) | The body, only when its tags match the target code |

There are four tags, and the script decides them from the target code.

- `general`: always on
- `compose`: the code imports Compose or has `@Composable`
- `test`: the file is in a test directory, or imports kotest / JUnit
- `library`: the nearest build file enables `explicitApi()` (or `--library` is passed)

The findings and the bodies of the chosen rules come out of a single run (`--show-rules`).
For example, for the Compose screen used in the evals (2 files), only 23 of the 60 rules are passed on.

## Bundled files

| File | Role |
|---|---|
| [`SKILL.md`](./kotlin-style/SKILL.md) | The review steps, and the entry to the setup |
| `references/rules/<rule ID>.md` | One rule, with its tags, category, detection method and summary in the frontmatter |
| [`scripts/check_style.py`](./kotlin-style/scripts/check_style.py) | Finds violations and candidates, and picks the rules to read (`--show-rules`, `--json`, `--diff BASE`, `--list-rules`) |
| [`scripts/test_check_style.py`](./kotlin-style/scripts/test_check_style.py) | Tests for the script (`python3 -m unittest`) |
| [`references/setup/report.md`](./kotlin-style/references/setup/report.md) | The steps to make the setup report and to add what was chosen |
| `references/setup/<item>.md` | How to add each item |
| [`scripts/setup_report.py`](./kotlin-style/scripts/setup_report.py) | Finds what is missing and writes the report (`report`). It also has `dismiss`, `restore`, `apply` and `notice` |
| [`scripts/test_setup_report.py`](./kotlin-style/scripts/test_setup_report.py) | Tests for the script above |
| [`assets/setup/items.json`](./kotlin-style/assets/setup/items.json) | The items the report lists |
| [`assets/setup/report.html`](./kotlin-style/assets/setup/report.html) | The template of the HTML report |
| [`references/preview-root/setup.md`](./kotlin-style/references/preview-root/setup.md) | The steps to add `PreviewRoot` to a project |
| [`references/preview-root/add-parameter.md`](./kotlin-style/references/preview-root/add-parameter.md) | How to add kinds and Environment switches |
| [`references/preview-root/generate-proposal.md`](./kotlin-style/references/preview-root/generate-proposal.md) | A proposal for generating previews of the same shape |
| [`scripts/preview_root.py`](./kotlin-style/scripts/preview_root.py) | Recommends the tier to install (`scan`) and places the kit in the project (`install`) |
| [`scripts/test_preview_root.py`](./kotlin-style/scripts/test_preview_root.py) | Tests for the script above |
| [`assets/preview-root/manifest.json`](./kotlin-style/assets/preview-root/manifest.json) | The tiers, the kinds, and the types each kind covers |
| [`assets/preview-root/kotlin/`](./kotlin-style/assets/preview-root/kotlin/) | The Kotlin files of the `PreviewRoot` kit, split into the core, the kinds of each tier, the Material 2 / 3 variants and the Android variant |

## Known limitations

- The script reads code with regular expressions and does not know types. Rules that need types are reported as candidates for the AI to confirm
- `launched-effect-without-suspend` decides by the names of well-known suspend functions. A `LaunchedEffect` that only calls the project's own suspend functions is also reported as a candidate
- When the project's CLAUDE.md or `.claude/rules/` disagree with the guide, the project's conventions win
- `preview_root.py scan` also reads parameter types with regular expressions. Types behind a typealias or an import alias are counted as types that have no kind
- The dark theme switch of `PreviewRoot` exists only on Android. Elsewhere there is no public API to replace the system setting that the theme reads
