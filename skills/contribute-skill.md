# contribute-skill

[日本語](./contribute-skill.ja.md)

A Claude Code skill that turns knowledge, patterns, and workflows from your project into a reusable Claude Code skill.
It automates everything up to opening a pull request to the [TBSten/skills](https://github.com/TBSten/skills) repository.

## Install

```sh
gh skill install tbsten/skills contribute-skill
```

## Usage

In the project that holds the knowledge, ask Claude Code, for example:

```
知見をスキルリポジトリに登録して: Kotlin Coroutines のエラーハンドリングパターン
```

```
このプロジェクトのテスト戦略をスキル化したい
```

## What happens

1. Collects knowledge from the current project's CLAUDE.md, rules, skills, and codebase
2. Shapes it into a skill
3. Creates the files following the conventions and the docs check of TBSten/skills, and opens a PR

## Requirements

- `git` installed
- `gh` CLI installed and authenticated with `gh auth login`
- Write access to the TBSten/skills repository (or a fork)
