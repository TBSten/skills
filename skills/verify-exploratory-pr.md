# verify-exploratory-pr

[日本語](./verify-exploratory-pr.ja.md)

Operational rules for exploratory PR verification driven by multiple parallel subagents
in a Kotlin project.

## Install

```sh
gh skill install tbsten/skills verify-exploratory-pr
```

## Overview

This skill operationalizes the "deep-audit a PR alongside its maintainer" workflow that emerged
across multiple OSS contribution phases on Kotlin projects (Android / JVM / KMP / Compose /
server-side Kotlin). It's the orchestrator's playbook: read it at the start of every iteration,
inject the relevant sections into each subagent's prompt, and run the termination checklist (SKILL.md §17)
after all five cats complete.

## When to use

Trigger this skill when you need to:

- Deep-audit a non-trivial PR over multiple iterations (typically 5–20)
- Coordinate **N parallel subagents** (default 5) each owning a distinct verification domain
- Track findings in a numbered ticket system without going noisy on the PR thread
- Decide when to **post a PR comment** vs. keep a finding in the ticket pool
- Run a maintainer-aware loop that adapts to maintainer response latency
- Stop cleanly at a deadline, with a retrospective and cluster analysis

If you're doing a single 60-min spike on `main` (no PR diff, no loop), use the sibling
[`verify-exploratory-nightly`](./verify-exploratory-nightly.md) instead.

## Five categories

| cat | Domain | Build needed |
|-----|--------|--------------|
| cat1 | Source code (static) | No |
| cat2 | PR / env / docs / CI | No |
| cat3 | Build / test (dynamic, isolated cache) | Yes |
| cat4 | e2e / happy path (MCP-driven) | Yes |
| cat5 | Comparison with sibling libraries / angles the other cats don't cover | Maybe |

See [`category-roles.md`](./verify-exploratory-pr/references/category-roles.md) for the
detailed per-cat angle list and sibling-library comparison targets per Kotlin project genre
(Compose / KMP utility / DI / annotation-processor / compiler plugin / server framework / test
library / build tooling).

## Core constraints (override everything else)

These two rules override every other instruction in the skill.

- **A. Never stop the loop** — after one verification pass finishes, go through the termination
  conditions in SKILL.md §17. If any is unmet, start the next pass right away. Don't ask the user what to do next
- **B. Reflect user feedback into the skill on the spot** — any new operational rule the user
  mentions even once goes into the skill's files in the same turn, not into ad-hoc prompt
  tweaks or session memory

## Temporary directory convention

All temporary files / logs / sandboxes / tickets live under:

```
.local/tmp/exploratory-pr-<id>/
├── FINAL-SUMMARY.md
├── problems/<NNNN>-<slug>.md
├── log/iter<N>-cat<X>-*.log
├── gradle-isolation/cat<N>/
├── iter<N>-poc/           # pre-PR-comment PoC sandboxes
└── iter<N>-cat<X>/sandbox/ # cat-owned source-mutation sandboxes
```

`<id>` is typically the PR number, or a range like `186-187` when auditing stacked PRs.

## Bundled scripts & templates

The deterministic parts of the loop are shipped as scripts (`bash` / `git` / `jq` / `gh`),
which the orchestrator and cats run as-is:

| Script / template | Purpose |
|-------------------|---------|
| `scripts/init-exploration.sh <pr-id>` | Scaffold the exploration directory + FINAL-SUMMARY.md skeleton (cluster-family table included) |
| `scripts/new-ticket.sh --cat N --severity P0..P3 --slug <slug> --id <pr-id>` | Atomic ticket numbering across all 5 parallel cats (no reservation ranges, no renumbering) + ticket skeleton |
| `scripts/pr-state.sh <pr>` | One JSON snapshot: force-push detection, new commits, maintainer-latency band, own-comment count vs the thresholds (warn above 8, stop above 12), unresolved review threads |
| `templates/kick-prompts/cat1.md … cat5.md` | Per-cat subagent kick prompts — the orchestrator substitutes only `<id>` and `<iter>` |

## References

The detailed operational rules are split across:

- [`category-roles.md`](./verify-exploratory-pr/references/category-roles.md) — per-cat
  domain, angle, MCP driver mapping; sibling-library comparison targets by project genre
- [`pdca-workflow.md`](./verify-exploratory-pr/references/pdca-workflow.md) — 5-step PDCA
  cycle for dynamic verification, which config files can be mutated for testing, how to confirm output
- [`ticket-format.md`](./verify-exploratory-pr/references/ticket-format.md) — numbering
  contract (script-allocated), directory layout, file format, severity guidelines, dedup
- [`pr-comment-policy.md`](./verify-exploratory-pr/references/pr-comment-policy.md) —
  posting threshold, cluster policy, saturation limits, mandatory pre-post PoC, self-correction
  format, latency-aware cadence
- [`cluster-families.md`](./verify-exploratory-pr/references/cluster-families.md) — C-1 …
  C-11 family classification for follow-up PR scope design
- [`retrospective-meta.md`](./verify-exploratory-pr/references/retrospective-meta.md) —
  past-feedback table, lag interpretation, how to maintain the table

## Prerequisites

- Git-managed Kotlin / Gradle project
- `gh` CLI authenticated; `jq` for the bundled scripts
- `.local/` in `.gitignore`
- Access to MCP drivers matching the kind of target (Playwright for web, Maestro for
  Android, IntelliJ-MCP for IDE plugins, etc.) — only required for cat4
- The orchestrator runs in an environment that allows N parallel subagents and background tasks
