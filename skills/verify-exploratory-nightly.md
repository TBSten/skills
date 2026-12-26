# verify-exploratory-nightly

[日本語](./verify-exploratory-nightly.ja.md)

A skill that runs a single 60-minute exploratory verification of a Kotlin project's `main` branch inside a nightly CI job.
It writes each finding to its own Markdown issue file and produces a SUMMARY.md at the end. It writes nothing to PRs or the repository (read-only).

## Install

```sh
gh skill install tbsten/skills verify-exploratory-nightly
```

## Usage

Ask it from a nightly CI job, for example `anthropics/claude-code-action` on a cron schedule.

```
Run the nightly exploratory verification on the main branch.
```

<details><summary>How it differs from the sibling skill verify-exploratory-pr</summary>

| | [`verify-exploratory-pr`](./verify-exploratory-pr.md) | verify-exploratory-nightly |
|--|----------------------------|---------------------------------|
| Target | a specific PR diff | the latest `main` |
| Time budget | loops until the deadline | 60 min, single shot |
| Parallelism | 5 parallel subagents | 1 agent, cat1 → cat5 in order |
| Output | PR comments + tickets | issue Markdown files only |
| Side effects | posts PR comments | none (read-only) |

</details>

## What It Does

It goes through five categories in order. Details are in [`references/categories.md`](./verify-exploratory-nightly/references/categories.md).

- **cat1 Static analysis** — KDoc, single source of truth, silent failures, type design, TODOs
- **cat2 CI logs and docs consistency** — nightly warnings, public API baseline drift, consistency of README / docs / CHANGELOG
- **cat3 Build and test** — actually runs the project's main `test` tasks
- **cat4 Upstream releases** — compares the latest Kotlin / Compose Multiplatform / Gradle / AGP with `libs.versions.toml`
- **cat5 Other angles** — comparison with similar libraries, launching the sample app, semver checks and so on

Each finding is written immediately to `.local/tmp/exploratory-nightly-<date>/issues/<NN>-<slug>.md`.
Findings so far survive even if the job times out.
At 50 minutes it stops exploring, and uses the last 10 minutes to merge duplicates and produce SUMMARY.md.
The issue file format is defined in [`references/issue-format.md`](./verify-exploratory-nightly/references/issue-format.md).

Notifications to Slack / Discord / GitHub Issues are out of scope for this skill.
To send them, have a later CI step read the files in `issues/` in `sort` order.

## Prerequisites and Limitations

- A Git-managed Kotlin / Gradle project (Android / JVM / KMP / Compose / server-side)
- `gh` CLI, `jq` and `curl` available in CI
- `.local/` in `.gitignore`
- A CI workflow file that launches the skill (e.g. `.github/workflows/nightly-checking.yml`) running on a schedule
- It never comments on PRs, files issues, pushes or touches branches. Results are left only as files
