# visual-explanation

[Japanese](./visual-explanation.ja.md)

**Give every human-facing explanation a first image that tells the story.** PR descriptions, ticket
descriptions (GitHub issues / Notion / Linear) and reports get a diagram, screenshot or real output
that the reader can grasp before reading any prose.

![Example image drawn with the bundled HTML template](./visual-explanation-example.png)

## Install

```sh
gh skill install tbsten/skills visual-explanation
```

Pair it with the [`visual-explanation` rule](../rules/visual-explanation.md), which holds the
policy (when and what to show). The rule is loaded automatically in every Claude Code session.

```sh
curl -fsSL https://rules.tbsten.me/i | bash -s -- visual-explanation
```

## Why a rule and a skill

| Part | Kind | Why |
|---|---|---|
| What to show for each kind of change, how to make it, where images live | rule | Must apply in every session, even when nobody remembers to ask |
| HTML template, screenshots, attaching to a PR, checking the body | skill ([`scripts/`](./visual-explanation/scripts/)) | Deterministic steps, so they are scripts instead of prose |
| Adding a slot to the PR template | skill setup step | Merging into an existing template needs judgment; the rule installer would overwrite it |

This rule and skill were extracted from another project, where the practice was written only in Claude's project memory.
The practice could stop if that memory were lost or the work moved to another environment, so this version writes
it into the repository.

## Workflow

| Step | What happens |
|---|---|
| Setup (once) | Install the rule, then [`scripts/setup-pr-template.sh`](./visual-explanation/scripts/setup-pr-template.sh) creates a PR template (if one already exists, it prints the snippet to add to it) |
| 1. Choose | Pick a format from the rule's table (Before / After, timeline, one-page summary, GIF, diff, `<details>` output, or nothing); [`references/formats.md`](./visual-explanation/references/formats.md) maps it to template parts |
| 2. Draw | Decide the one sentence and the diagram type for each image (`1 枚の作り方` in [`references/formats.md`](./visual-explanation/references/formats.md)). Copy [`assets/template.html`](./visual-explanation/assets/template.html) outside the repo and write one `<section id>` per image. Build the content from real run results and real data |
| 3. Capture | [`scripts/capture.mjs`](./visual-explanation/scripts/capture.mjs) screenshots each section in light and dark at 420px wide, scale 3. It prints `WARN:` when a heading is missing, duplicated or over 40 characters, and when content overflows horizontally. Where screen recording is impossible (cloud sessions), draw real logs frame by frame and join them with [`scripts/make-gif.sh`](./visual-explanation/scripts/make-gif.sh) |
| 4. Attach | [`scripts/attach-pr-assets.sh`](./visual-explanation/scripts/attach-pr-assets.sh) commits the images to `.github/pr-assets/`, removes them in the next commit, and prints SHA-pinned URLs (public: `raw.githubusercontent.com`, private: `blob/<sha>/...?raw=true`) |
| 5. Check | [`scripts/check-body.mjs`](./visual-explanation/scripts/check-body.mjs) checks the body and fails when any of these holds: there is no diagram or image (only ```` ```diff ```` counts among code blocks), the first visual is outside the "What I did" / "Background" section, an image has no alt or a file-name alt, a URL points to a branch instead of a SHA, or URL styles are mixed |

## Scripts

| Script | Input | Output |
|---|---|---|
| `capture.mjs <html> <out-dir> [--width] [--scale] [--schemes]` | HTML with `<section id>` | `OK` + JSON list of PNGs + `WARN:` lines |
| `make-gif.sh [--delay] [--width] <out.gif> <frame.png>...` | numbered frames from `capture.mjs` (needs ffmpeg) | `OK`, GIF path and size (warns over 500 KB) |
| `attach-pr-assets.sh [--visibility] [--push] <file>...` | PNG files, run on a PR branch | `OK`, the SHA, Markdown image lines |
| `setup-pr-template.sh [<repo-root>]` | repository | `CREATED` / `ALREADY` / `NEEDS_MERGE` per template (incl. `PULL_REQUEST_TEMPLATE/` dirs) + snippet |
| `check-body.mjs [--no-visual] <body.md \| ->` | PR / ticket body | `OK` or `NG:` lines (exit 1) |

`attach-pr-assets.sh` exits without doing anything when any of these holds:

- the branch is `main` / `master` / `develop`, or HEAD is detached
- other changes are staged
- a file name has characters outside `[A-Za-z0-9._-]`
- a name collides with another input or an existing file in `.github/pr-assets/`

Pass `--no-visual` to `check-body.mjs` for CI-only or
config-only changes, where the format table allows no image. `capture.mjs` uses only Chrome / Chromium's headless command line (no npm packages);
if Chrome cannot be found, set `CHROME_PATH` to the executable path.

## Files

```
visual-explanation/
├── SKILL.md
├── references/formats.md            # template parts per format, how to make one image, GIF from real logs
├── assets/
│   ├── template.html                # light / dark tokens, compare, timeline, code, steps, recommendation score, bars, conclusion
│   └── pull_request_template.md     # used by setup-pr-template.sh
└── scripts/
    ├── capture.mjs
    ├── make-gif.sh
    ├── attach-pr-assets.sh
    ├── setup-pr-template.sh
    └── check-body.mjs
```
