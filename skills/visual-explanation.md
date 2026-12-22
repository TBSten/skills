# visual-explanation

[Japanese](./visual-explanation.ja.md)

A skill that adds a diagram, screenshot or real output to PR descriptions, ticket descriptions (GitHub issues / Notion / Linear) and reports, so the reader gets the point before reading any prose.
Images are drawn with the bundled HTML template, captured as PNGs and embedded in the PR with SHA-pinned URLs.

![Example image drawn with the bundled HTML template](./visual-explanation-example.png)

## Install

Install both the skill and the [`visual-explanation` rule](../rules/visual-explanation.md), which holds the policy (when and what to show).
The rule is loaded automatically in every Claude Code session, so images get added to PRs and tickets without being asked.

```sh
gh skill install tbsten/skills visual-explanation
```

```sh
curl -fsSL https://rules.tbsten.me/i | bash -s -- visual-explanation
```

## Usage

```
Add Before / After screenshots to this PR.
```

The first time, ask it to add a "first image" slot to the PR template (`Add an image slot to the PR template`).
If a template already exists, it prints a snippet to add instead of overwriting it.

## What It Does

1. **Choose** — Picks a format for the kind of change (Before / After, timeline, one-page summary, GIF, diff, output in `<details>`, or none)
2. **Draw** — Decides the one sentence each image should convey and draws it in [`assets/template.html`](./visual-explanation/assets/template.html) from real run results and real data
3. **Capture** — Captures light / dark PNGs per section with headless Chrome. Where screen recording is impossible, it draws real logs frame by frame and turns them into a GIF
4. **Attach** — Commits the images to the PR branch once, removes them in the next commit, and produces SHA-pinned URLs. The images do not stay in the final tree
5. **Check** — Checks that the body has an image, that the first image is in the "What" / "Background" section, and that alt text and URL forms are correct

The parts for each format and how to make one image are in [`references/formats.md`](./visual-explanation/references/formats.md). Script inputs and outputs are in [`SKILL.md`](./visual-explanation/SKILL.md).

## Prerequisites and Limitations

- Capturing needs Chrome / Chromium (no npm packages). If it is not found, set `CHROME_PATH` to the executable
- Making GIFs needs ffmpeg
- The attach script exits without doing anything if any of these hold
  - The branch is `main` / `master` / `develop`, or HEAD is detached
  - Other changes are already staged
  - A file name contains characters outside `[A-Za-z0-9._-]`
  - Names collide with each other or with existing files in `.github/pr-assets/`
- Changes that need no image, such as CI-only or config-only changes, may go without one
