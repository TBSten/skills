---
status: Experimental
group: Git / GitHub
---

# visual-explanation Rule

[日本語](./visual-explanation.ja.md)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) rule.
It makes Claude start every human-facing explanation (PR descriptions, ticket descriptions, reports)
with something visual: a diagram, a screenshot, a video or real output.

## Install

```bash
curl -fsSL https://rules.tbsten.me/i | bash -s -- visual-explanation
```

The rule is a single file, [`RULE.md`](./visual-explanation/RULE.md), installed as `.claude/rules/visual-explanation.md`.
Installing the [`visual-explanation` skill](../skills/visual-explanation.md), which does the mechanical work, is recommended as well.

```bash
gh skill install tbsten/skills visual-explanation
```

The skill provides the HTML template, the screenshot script, the script that attaches images to a PR with SHA-pinned URLs, a body checker and the PR template setup.
The rule tells Claude to use the skill when it is installed.

## Usage

No special request is needed. The rule does not limit itself to any paths, so it is always loaded.
Ask Claude to write a PR body, a ticket description or a report for humans as usual, and the rule applies.

## What happens

Claude puts the first image at the top of "What I did" (or "Background" for tickets), and the prose supports it. What to show depends on the kind of change.

| Change or content | What to show |
|---|---|
| Visuals or output change | Before / After from the real thing |
| Bug or root cause | A mechanism diagram |
| New API or feature | A one-page summary |
| Things that move (CLI, UI) | A GIF / video made from a real run |
| Deletion or move | A removed / kept diagram |
| New ticket | A now / goal diagram |
| A few lines changed | A diff code block |
| Nothing visual | Real output inside `<details>` |
| CI or config only | No image |

Before drawing, Claude decides the one sentence the image says and uses it as the heading (no sentence, no image).
Images are built from real runs, never mocks. The detailed rules for making them (colors, width, alt text and so on) are in [`RULE.md`](./visual-explanation/RULE.md).

Images live here:

- **PR** — committed to `.github/pr-assets/` on the PR branch and removed in the next commit. The body links the URL pinned to that commit SHA (never a branch URL). Keep each image under ~500 KB
- **Ticket** — attached in the ticket tool, or a SHA-pinned URL as with PRs when that is not possible

## Requirements and limitations

- With merge commits, the commit that added the image stays in main's history. With squash merges it does not, but the commit the URL points to is reachable only from the PR
- The rule does not bundle a PR template. The installer overwrites files in the current directory, so a bundled template would clobber an existing one. The skill's [`setup-pr-template.sh`](../skills/visual-explanation/scripts/setup-pr-template.sh) handles the template instead
