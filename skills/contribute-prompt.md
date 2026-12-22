# contribute-prompt

[日本語](./contribute-prompt.ja.md)

A Claude Code skill for contributing project knowledge to the [TBSten/skills](https://github.com/TBSten/skills) repository as a one-shot prompt.

## Install

```sh
gh skill install tbsten/skills contribute-prompt
```

## Overview

This skill turns project-specific knowledge into a one-shot prompt and automates everything up to opening a pull request to the TBSten/skills repository. A one-shot prompt is a Markdown instruction file distributed via a raw URL. Users just paste it into Claude Code to run it, with no skill installation required. It suits steps that finish in a single run, such as setup and scaffolding.

## Usage

After installing the skill, ask Claude Code in the project that holds the knowledge, for example:

```
知見をプロンプトとして登録して: この CI セットアップ手順
```

```
contribute prompt: このスキャフォールド手順をワンショットプロンプトにしたい
```

## What it does

1. **Collects knowledge** from the current project's CLAUDE.md, rules, skills, and codebase
2. **Organizes** the knowledge into a self-contained one-shot prompt
3. **Clones** TBSten/skills to a temp directory
4. **Creates** `prompts/<name>/PROMPT.md`, detail docs, and README table rows following the repository's conventions, and passes the docs check ([`scripts/docs-check/check.sh`](../scripts/docs-check/check.sh))
5. **Creates a PR** against TBSten/skills and validates its title/body format

## Requirements

- `git` installed
- `gh` CLI installed and authenticated with `gh auth login`
- Write access to the TBSten/skills repository (or a fork)
