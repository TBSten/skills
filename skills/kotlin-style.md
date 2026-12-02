# kotlin-style

[日本語](./kotlin-style.ja.md)

A Claude Code skill that reviews Kotlin / Compose code against TBSten's Kotlin style.
A bundled Python script finds the violations a machine can decide, and the AI reads the style guide for the ones that need types or intent.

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

Without a target, it reviews the uncommitted changes, or the diff against the base branch. When it reviews a diff, it only points at the lines that were added or changed.

## What it does

1. Decides the target (files, directories, or a diff)
2. Runs `scripts/check_style.py` to collect the violations a machine can decide and the candidates that need a check
3. Confirms the candidates by looking at types and call targets, and reads the code for the rules the script does not cover
4. Reports a table per file: line, rule ID, finding, and how to fix it

It only changes code when the user asks for it.

## The style

The guide is [`kotlin-style/references/style.md`](./kotlin-style/references/style.md). The main rules are:

| Rule ID | What it says | Detected by |
|---|---|---|
| `no-unsafe-cast` | Do not use `as`; use `as? ?: throw <dedicated exception>` | script |
| `no-not-null-assertion` | Do not use `!!` | script |
| `no-std-precondition` | Do not use the standard `check` / `require` / `error`. A `require` the project defines inside a scope is fine | script |
| `no-newline-concat` | Write multi-line strings with `trimIndent()` or `buildString` | script |
| `no-star-import` | Do not use star imports | script |
| `final-newline` | End every file with a newline | script |
| `const-pascal-case` | Name `const val` in PascalCase (`MaxRetryCount`) | script |
| `file-long` / `file-too-long` | Consider splitting at 300 lines, split at 500 | script |
| `no-else-on-sealed-when` | No `else` in a `when` over a sealed type or enum | script (candidate) |
| `launched-effect-without-suspend` | Do not use `LaunchedEffect` when nothing in it suspends | script (candidate) |
| `named-arguments` | Use named arguments by default; when in doubt, name them | review |
| `prefer-function-over-sealed-dispatch` | Use a function instead of a sealed type when the `when` exhaustiveness is not used | review |
| `kotest-free-spec` | Tests use kotest FreeSpec, with names that say what they guarantee | review |

It also covers expression bodies, early returns, comments that only say why, minimal visibility, and dedicated exceptions and KDoc for libraries.

"script (candidate)" marks rules that cannot be decided without types or call targets. The script reports them as candidates, and the AI confirms them before reporting.
For example, an `else` is only a violation when the subject of the `when` is a sealed type or an enum.

## Bundled files

| File | Role |
|---|---|
| `SKILL.md` | The review steps |
| `references/style.md` | The style guide (rule ID, scope, how it is detected, examples) |
| `scripts/check_style.py` | Finds the machine-decidable violations and the candidates (supports `--json` and `--diff BASE`) |
| `scripts/test_check_style.py` | Tests for the script (`python3 -m unittest`) |

## Known limitations

- The script reads code with regular expressions and does not know types. Rules that need types are reported as candidates for the AI to confirm
- `launched-effect-without-suspend` decides by the names of well-known suspend functions. A `LaunchedEffect` that only calls the project's own suspend functions is also reported as a candidate
- When the project's CLAUDE.md or `.claude/rules/` disagree with the guide, the project's conventions win
