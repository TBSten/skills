# status-board

[日本語](./status-board.ja.md)

**Collapse everything you have in flight into a single HTML page.** A dependency-graph SVG plus an
epic-by-epic kanban, built so that "what is waiting on a human" and "what is next" read at a glance.

![Example of the HTML produced by status-board](./status-board-overview.png)

- **Graph (top)** — dependencies flow left to right. Dashed frames are epics, a red hexagon is 🙋 blocked on a human, and the gold `NEXT 1` marks the next move.
  Human-blocked items and open decisions sit directly beneath the ticket they hold up, with a dashed red arrow rising into it
- **Kanban (bottom)** — one band per epic, showing columns only for the statuses its tickets actually have
- **Detail panel (right)** — body, dependencies (prerequisite / blocked-by / next), and linked PRs for the current selection
- **Filter row (top)** — status chips; pressing one dims that status's tickets in the graph and removes its column from the kanban

## Install

```sh
gh skill install tbsten/skills status-board
```

## Usage

Ask Claude Code like this:

- "Summarize where things stand", "Put my work status on one page"
- "Show me what is stuck", "Visualize where my PRs are blocked"
- "Put the questions for me in ask" (lists the open points with options, and collects the answers in the browser)

Use it when several PRs or work streams run in parallel, when you want an overview of a PR stack or of what is left in a migration, or when you need one page to show someone the current state.

## What happens

The skill collects GitHub PRs and issues, local branches, and **the open questions and human-blocked items that only exist in the conversation**,
then writes a **standalone single file** to `.local/status-board/<yyyy-MM-dd-HH-mm>.html`.
CSS and JS are inlined, so it just opens in a browser. Every run regenerates from scratch; nothing is merged with the previous run.

The generated page lets you do the following.

| Feature | What you can do |
|---|---|
| Ask boxes | Items with `ask`, and nodes waiting on a human, show a question box and an answer box in the detail panel. Writing an answer flips the chip to `✓ 回答済`. Answers are stored in `localStorage` and carry over to the next generated file as long as the id is the same |
| Multi-select and export | Shift-click several tickets and press `SVG` / `PNG` to export the whole graph with only the selected tickets and their neighbours lifted out. It drops straight into a PR or issue description |
| Upstream / downstream trace | Buttons in the detail panel light everything transitively reachable from that ticket, showing "what stalls if this is stuck" at a glance |
| NEXT tour | The `▶ NEXT` button or the `N` key selects NEXT 1 → 2 → 3 in turn |
| Share card | The `カード` button in the header exports a 1200×630 PNG (OGP aspect ratio). Selection and trace highlighting are baked in |
| Folding epics | Clicking an epic label folds it into one node. Epics whose tickets are all closed start folded. Epics can be nested up to three levels with `parent` |

Drag to pan and wheel to zoom. Selection, filters and traces are kept in the URL query, so copying the URL shares the same view.

<details><summary>Keyboard and detailed display rules</summary>

- `/` focuses search, `F` toggles fullscreen, `N` steps the tour, `Esc` backs out one layer at a time (fullscreen → trace → tour → selection). `prefers-reduced-motion` is honoured
- Zooming out triggers semantic zoom, which omits detail lines so the whole graph stays readable
- Selection and hover keep what you picked and its neighbours (upstream and downstream) at full strength and sink everything else. Neighbours are kept so you can still read what a ticket connects to
- They do not light the whole connected component. In a single-chain PR stack that would light everything from one click. Use the trace when you want the whole chain
- A kanban column with more than 10 cards wraps into side-by-side stacks of 10

</details>

The data format is in [`references/data-schema.md`](./status-board/references/data-schema.md), and the generation and verification steps are in [`SKILL.md`](./status-board/SKILL.md).

## Requirements and limitations

- A git repository. If it is on GitHub, PRs and issues are picked up too. No assumptions about language or framework
- Required: `node` (any version with ESM), `git`
- Optional: `gh` (GitHub CLI, authenticated). Without it, the board is built from local git only
- Optional: Playwright MCP. Without it verification is skipped and reported as skipped
- Add the output directory (`.local/`) to `.gitignore` to keep the working tree clean (the skill checks this at startup and offers to add it)
- Some browsers disable `localStorage` for `file://` URLs. To keep ask-box answers, open the page through the bundled [`scripts/serve.mjs`](./status-board/scripts/serve.mjs)
- The only external reference is a Google Fonts `<link>`; offline it falls back to other fonts. Fonts are not embedded in SVG / PNG exports
- The graph is a dependency graph only. Edges must run left lane → right lane; same-lane and reversed edges are rejected because the routing breaks
