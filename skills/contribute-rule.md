# contribute-rule

[日本語](./contribute-rule.ja.md)

A Claude Code skill that turns conventions and best practices from your project into a reusable Claude Code rule.
It automates everything up to opening a pull request to the [TBSten/skills](https://github.com/TBSten/skills) repository.

## Install

```sh
gh skill install tbsten/skills contribute-rule
```

## Usage

In the project that holds the knowledge, ask Claude Code, for example:

```
この規約をルールとして登録して: Kotlin のコーディング規約
```

```
contribute rule: このプロジェクトのコミットメッセージルール
```

## What happens

1. Collects knowledge from the current project's CLAUDE.md, rules, and codebase
2. Shapes it into a rule (RULE.md and the detail docs)
3. Creates the files following the conventions and the docs check of TBSten/skills, and opens a PR

## Requirements

- `git` installed
- `gh` CLI installed and authenticated with `gh auth login`
- Write access to the TBSten/skills repository (or a fork)
