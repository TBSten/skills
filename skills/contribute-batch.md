# contribute-batch

[日本語](./contribute-batch.ja.md)

A Claude Code skill that triages multiple pieces of project knowledge into skills / rules / prompts and contributes them to the [TBSten/skills](https://github.com/TBSten/skills) repository in a single pull request.
To contribute just one piece of knowledge of a known type, use contribute-skill / contribute-rule / contribute-prompt instead.

## Install

```sh
gh skill install tbsten/skills contribute-batch
```

## Usage

In the project that holds the knowledge, ask Claude Code, for example:

```
知見をまとめて contribute して: このプロジェクトのセットアップ手順と運用規約
```

```
contribute batch: CLAUDE.md と .claude/rules/ の知見を仕分けして PR にまとめたい
```

## What happens

1. Collects multiple pieces of knowledge from the current project's CLAUDE.md, rules, skills, and codebase
2. Decides for each piece whether it becomes a skill, a rule, a prompt, or is skipped, and shows the result as a table for you to confirm
3. Creates the artifacts in parallel with subagents (max 5)
4. Updates the README tables, runs a self-review, and opens one PR

## Requirements

- `git` installed
- `gh` CLI installed and authenticated with `gh auth login`
- Write access to the TBSten/skills repository (or a fork)
