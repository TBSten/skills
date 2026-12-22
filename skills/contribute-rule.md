# contribute-rule

[日本語](./contribute-rule.ja.md)

A Claude Code skill for contributing project knowledge to the [TBSten/skills](https://github.com/TBSten/skills) repository as a rule.

## Install

```sh
gh skill install tbsten/skills contribute-rule
```

## Overview

This skill turns project-specific conventions, best practices, and guidelines into a reusable Claude Code rule. It then automates everything up to opening a pull request to the TBSten/skills repository.

## Usage

After installing the skill, ask Claude Code in the project that holds the knowledge, for example:

```
この規約をルールとして登録して: Kotlin のコーディング規約
```

```
contribute rule: このプロジェクトのコミットメッセージルール
```

## What it does

1. **Collects knowledge** from the current project's CLAUDE.md, rules, and codebase
2. **Organizes** the knowledge into a rule format (RULE.md)
3. **Clones** TBSten/skills to a temp directory
4. **Creates** rule files following the repository's conventions and passes the docs check ([`scripts/docs-check/check.sh`](../scripts/docs-check/check.sh))
5. **Creates a PR** against TBSten/skills with all required files

## Requirements

- `git` installed
- `gh` CLI installed and authenticated with `gh auth login`
- Write access to the TBSten/skills repository (or a fork)
