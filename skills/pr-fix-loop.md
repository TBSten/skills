# pr-fix-loop

[日本語](./pr-fix-loop.ja.md)

A skill that handles CI failures and review comments across multiple GitHub PRs in one invocation and drives the PRs to green.
Call it periodically with `/loop` and your PRs keep moving while they sit.

## Install

```sh
gh skill install tbsten/skills pr-fix-loop
```

## Usage

Call it with a list of PR numbers. Combined with `/loop`, it repeats at a fixed interval.

```
/pr-fix-loop 179 180 181
/loop 10m /pr-fix-loop 179 180 181
```

It works for both stacked PRs (whose base is another PR's branch) and independent PRs.
Even a single PR is a fit when you want CI fixes and review-comment handling done together.

## What happens in one invocation

1. Rebases each PR branch onto the latest of its own base
2. Fetches CI status, review threads, and issue comments in one batch
3. Classifies each failing check as lint / binary-compat / build / test / transient infra and hands the fix to the matching `fix-ci-*` skill
4. Fixes review comments, commits, pushes, and resolves the threads
5. Re-rebases stacked PRs in order, starting from the parent
6. Exits after a set number of consecutive no-change passes (default 5)

Each pass reports progress as a per-PR table plus `(no-change streak: N/limit)`.

## Safety behavior

- On a rebase conflict, it aborts and defers to the next pass. It never auto-merges
- Before tidying commits it always takes a backup, and restores it on failure
- If no matching `fix-ci-*` skill exists, it only summarizes the failing log and reports. It never runs off to fix things by hand
- Branch and base relationships are re-read from `gh` every pass, so reorders and renames are followed

Detailed classification rules and operations are in [`SKILL.md`](./pr-fix-loop/SKILL.md) and [`references/`](./pr-fix-loop/references/).

## Prerequisites

- A Git repository with PRs on GitHub
- `gh` (GitHub CLI) authenticated (`gh auth status`) and `jq` (the scripts verify both)
- `.local/` in `.gitignore` (the streak/backup markers live there)
- To run unattended at a fixed interval, pair it with a loop driver skill (e.g. `/loop`)
- Optional: project-local `fix-ci-*` skills to delegate to (lint / binary / build / test / pr-comments)
- Any language works. Examples use Kotlin/Gradle task names (`ktlintCheck`, `apiCheck`, etc.); substitute your project's task names
