# kotlin-style

[日本語](./kotlin-style.ja.md)

A Claude Code skill that reviews Kotlin / Compose code against TBSten's Kotlin style.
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

## What happens in a review

1. The bundled [`scripts/check_style.py`](./kotlin-style/scripts/check_style.py) reports the violations a machine can decide, and the candidates that need a check
2. The AI confirms the candidates by looking at types and call targets, and reads the code against the rules that need judgment
3. It reports a table per file: line, rule ID, finding, and how to fix it

It only changes code when the user asks for it.
The AI does not read every rule. The script passes on the bodies of only the rules that apply to the target code, which saves context.

## The style

The rules live in [`kotlin-style/references/rules/`](./kotlin-style/references/rules/), one file per rule.
`python3 scripts/check_style.py --list-rules` prints them grouped by category. The main ones are:

- **Naming**: `const val` in PascalCase, do not name a `CoroutineScope` `scope`, put the storage place in the name of a cache implementation (`InMemoryUserCache`), name extension files `XxxExt.kt`
- **Null and types**: no `as` and no `!!`, do not pass values as `Pair` / `Triple`, model state as a `sealed interface`, write time as Duration literals
- **Conditions and branches**: only `<` and `<=` as comparison operators, avoid negated conditions, no `else` in a `when` over a sealed type or enum, do not nest `if` 3 or more levels deep
- **Exceptions and errors**: do not use the standard `check` / `require` / `error`, avoid APIs that can crash such as `first()`
- **Functions and API shape**: named arguments by default, function references for lambdas that only pass a value on, no default values for callbacks
- **Comments and KDoc**: comments say why, put a half-width space between Japanese and ASCII letters or digits
- **Formatting and files**: one argument per line when there are two or more, no star imports, consider splitting at 300 lines
- **Project and maintenance**: `allWarningsAsErrors = true`, do not leave `println`
- **Compose UI**: no `LaunchedEffect` when nothing suspends, wrap previews in `PreviewRoot`
- **Tests**: write tests with kotest FreeSpec, with names in Japanese that say what they guarantee

## Setup report

Lists, as an HTML page, the things a project should have and does not have yet.
On the page, choose add, later or not needed for each item and copy the prompt. Hand it to the AI, and it adds what you chose.
Items marked as not needed are no longer counted as missing.

It checks 5 items: the `PreviewRoot` kit, `allWarningsAsErrors = true`, the Kotlin settings in `.editorconfig`, an `AndroidConfig` object, and a kotest dependency.
When a project that has never been given a report lacks something, the review ends with one sentence about it.
Your choices are kept in `.claude/kotlin-style-setup.json` in the project.

## `PreviewRoot`

A kit that lets you operate a Compose preview from the interactive preview.
Wrap a preview as `= PreviewRoot { }` and pass its arguments through `stringParameter` and the like, and a control panel appears below the preview.
Changing a value in the panel redraws the composable on the spot.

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

Density, font scale, RTL, the background color and so on can be switched from the panel without writing anything.
The skill counts the parameter types of the project's composables and places only the parts that are needed. Files edited in the project are not overwritten.

<details>
<summary>How to write it</summary>

| What you want | How to write it |
|---|---|
| Change a value | `stringParameter(default = ...)`, `intParameter(default = 3, range = 0..5)`, and so on |
| Try values that tend to break the layout | `hints = listOf("name" to value)` |
| Pass to a nullable argument | `stringParameter.nullable(...)` |
| Pass to a value and `onValueChange` pair | `stringParameter.state(...)` |
| Choose the presentation | `.slider` / `.field` / `.stepper` for numbers, `.row` / `.dropdown` / `.radio` for choices |
| See that a callback was called | `event(name = "onClick")`; with arguments, `valueEvent(...)`, `valueEvent2(...)`, `valueEvent3(...)` |
| Also change a state of the preview when called | `event(name = "onDismiss") { visible = false }` |
| Pass a type that has no dedicated `xxxParameter` (kind) | `choiceParameter(default = ..., hints = ...)`, `enumParameter(default = ...)` |
| List the values of `@PreviewParameter` with names | Extend `NamedPreviewParameterProvider` and list `"name" to value` |

</details>

## Known limitations

- When the project's CLAUDE.md or `.claude/rules/` disagree with the guide, the project's conventions win
- The script reads code with regular expressions and does not know types. Rules that need types are reported as candidates for the AI to confirm
- `launched-effect-without-suspend` decides by the names of well-known suspend functions. A `LaunchedEffect` that only calls the project's own suspend functions is also reported as a candidate
- `PreviewRoot` also reads parameter types with regular expressions when it counts them. Types behind a typealias or an import alias are counted as types that have no kind
- The dark theme switch of `PreviewRoot` exists only on Android
