# contribute-skill

[日本語](./contribute-skill.ja.md)

A Claude Code skill for contributing project knowledge to the [TBSten/skills](https://github.com/TBSten/skills) repository.

## Install

```sh
gh skill install tbsten/skills contribute-skill
```

## Overview

This skill turns project-specific knowledge, patterns, and workflows into a reusable Claude Code skill. It then automates everything up to opening a pull request to the TBSten/skills repository.

## Usage

After installing the skill, ask Claude Code in the project that holds the knowledge, for example:

```
知見をスキルリポジトリに登録して: Kotlin Coroutines のエラーハンドリングパターン
```

```
contribute skill: このプロジェクトのテスト戦略をスキル化したい
```

## What it does

1. **Collects knowledge** from the current project's CLAUDE.md, rules, skills, and codebase
2. **Organizes** the knowledge into the skill format
3. **Clones** TBSten/skills to a temp directory
4. **Creates** skill files following the repository's conventions and passes the docs check ([`scripts/docs-check/check.sh`](../scripts/docs-check/check.sh))
5. **Creates a PR** against TBSten/skills with all required files

## Requirements

- `git` installed
- `gh` CLI installed and authenticated with `gh auth login`
- Write access to the TBSten/skills repository (or a fork)
