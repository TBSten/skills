# verify-exploratory-pr

[日本語](./verify-exploratory-pr.ja.md)

A skill that verifies a PR in a Kotlin project (Android / JVM / KMP / Compose / server-side Kotlin) exploratorily, with multiple subagents in parallel.
It audits an OSS PR deeply alongside its maintainer and tracks findings without going noisy on the PR thread.

## Install

```sh
gh skill install tbsten/skills verify-exploratory-pr
```

## Usage

Ask for the PR you want verified.

```
Run exploratory verification on PR #186
Audit stacked PRs #186 and #187 from multiple angles
```

It fits when you want to examine a non-trivial PR deeply over several verification passes (typically 5 to 20).
If you only want a single 60-minute look at **main** rather than a PR diff, use the sibling skill [`verify-exploratory-nightly`](./verify-exploratory-nightly.md).

## What happens

Each verification pass runs subagents for these five angles (categories) in parallel (5 in parallel by default).

| category | Domain | Build needed |
|-----|--------|--------------|
| cat1 | Source code (static) | No |
| cat2 | PR / env / docs / CI | No |
| cat3 | Build / test (dynamic, isolated cache) | Yes |
| cat4 | e2e / happy path (MCP-driven) | Yes |
| cat5 | Comparison with sibling libraries / angles the other cats don't cover | Maybe |

- Findings are stored as numbered tickets under `.local/tmp/exploratory-pr-<id>/problems/`
- Only findings confirmed by a PoC before posting become PR comments. It warns when its own comments pile up, and stops posting when they grow further
- At the deadline, it writes a retrospective and a grouping of findings (cluster analysis) into `FINAL-SUMMARY.md` and stops

The operational rules, such as each category's angles and the posting criteria, are in [`SKILL.md`](./verify-exploratory-pr/SKILL.md) and [`references/`](./verify-exploratory-pr/references/).

## Things to know

- After one pass finishes, it starts the next one automatically until the termination conditions are met. It doesn't ask the user what to do next
- Any operational rule the user points out, even once, is written into the skill's files on the spot

## Prerequisites

- Git-managed Kotlin / Gradle project
- `gh` CLI authenticated; `jq` for the bundled scripts
- `.local/` in `.gitignore`
- Access to MCP drivers matching the kind of target (Playwright for web, Maestro for
  Android, IntelliJ-MCP for IDE plugins, etc.) — only required for cat4
- The orchestrator runs in an environment that allows N parallel subagents and background tasks
