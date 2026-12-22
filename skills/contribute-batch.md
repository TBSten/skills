# contribute-batch

[日本語](./contribute-batch.ja.md)

A Claude Code skill for triaging multiple pieces of project knowledge into skills / rules / prompts and contributing them to the [TBSten/skills](https://github.com/TBSten/skills) repository in a single pull request.

## Install

```sh
gh skill install tbsten/skills contribute-batch
```

## Overview

This skill acts as an orchestrator that coordinates several tasks. It collects multiple pieces of knowledge from the current project and triages each one into skill / rule / prompt (some may be skipped). Subagents create the artifacts in parallel, and everything is bundled into one pull request to the TBSten/skills repository. Use contribute-skill / contribute-rule / contribute-prompt instead when you only need a single artifact of a known type.

## Usage

After installing the skill, ask Claude Code in the project that holds the knowledge to contribute it in bulk, for example:

```
知見をまとめて contribute して: このプロジェクトのセットアップ手順と運用規約
```

```
contribute batch: CLAUDE.md と .claude/rules/ の知見を仕分けして PR にまとめたい
```

## What it does

1. **Collects** multiple pieces of knowledge from the current project's CLAUDE.md, rules, skills, and codebase
2. **Triages** each piece into skill / rule / prompt (or skip), shows the result as a table, and confirms it with you
3. **Prepares a workspace** via the bundled [`scripts/setup-workspace.sh`](./contribute-batch/scripts/setup-workspace.sh) (clone and create a working branch; running it again gives the same result)
4. **Creates artifacts in parallel** with subagents (max 5), each following the repository's contribute guides
5. **Integrates** the results: updates the README tables, runs self-reviews (including the docs check [`scripts/docs-check/check.sh`](../scripts/docs-check/check.sh)), commits in meaningful units, and creates **one PR**

## Requirements

- `git` installed
- `gh` CLI installed and authenticated with `gh auth login`
- Write access to the TBSten/skills repository (or a fork)
