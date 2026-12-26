# contribute-prompt

[日本語](./contribute-prompt.ja.md)

A Claude Code skill that turns knowledge from your project into a one-shot prompt and automates everything up to opening a pull request to the [TBSten/skills](https://github.com/TBSten/skills) repository.
A one-shot prompt is a Markdown instruction file distributed via a raw URL, and users just paste it into Claude Code to run it (no skill installation required).
It suits steps that finish in a single run, such as setup and scaffolding.

## Install

```sh
gh skill install tbsten/skills contribute-prompt
```

## Usage

In the project that holds the knowledge, ask Claude Code, for example:

```
知見をプロンプトとして登録して: この CI セットアップ手順
```

```
このスキャフォールド手順をワンショットプロンプトにしたい
```

## What happens

1. Collects knowledge from the current project's CLAUDE.md, rules, skills, and codebase
2. Shapes it into a self-contained one-shot prompt
3. Creates the prompt itself, the detail docs, and the README table rows following the conventions and the docs check of TBSten/skills, and opens a PR

## Requirements

- `git` installed
- `gh` CLI installed and authenticated with `gh auth login`
- Write access to the TBSten/skills repository (or a fork)
