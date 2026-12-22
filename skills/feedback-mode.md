# feedback-mode

[日本語](./feedback-mode.ja.md)

Build a **debug-only feedback mode** into your app, and let Claude Code triage the feedback it collects.

[![Demo: picking a heading on an Astro docs site and sending a comment](./feedback-mode-demo.gif)](./feedback-mode-demo.mp4)

Picking a heading on an Astro docs site, writing a comment and sending it (about 50 s; [video (mp4)](./feedback-mode-demo.mp4)).

> The skill body is written in Japanese. This page is an English overview.

## Install

```sh
gh skill install tbsten/skills feedback-mode
```

## Overview

In the feedback mode, a tester (or you) selects a UI part in the running app and writes a comment.
The app attaches context automatically (which part, the screen state, recent logs, a screenshot with the
selected part outlined) and stores **one record per feedback** in a feedback inbox. Claude Code then reads the inbox,
splits the records into implement / investigate / design work for subagents, archives the handled ones, and reports.

References and assets/templates are split **by the layer of what they share**. Ideas that hold on every platform (`concepts/`), per-platform structure that does not depend on the framework (`platforms/`), and per-framework implementations (`frameworks/`) never share a file. [`references/catalog.md`](./feedback-mode/references/catalog.md) is the map that links the layers. On start the skill decides which stage it is in from whether an inbox and wiring exist ([`scripts/detect.sh`](./feedback-mode/scripts/detect.sh)), and reads only the entry of that stage's procedure ([`references/workflows/`](./feedback-mode/references/workflows/)):

| Verdict | Situation | What is read |
|---|---|---|
| `setup` | no inbox, no wiring | [`references/workflows/setup.md`](./feedback-mode/references/workflows/setup.md) plus **one** platform file and **one** framework file (e.g. `platforms/browser.md` and `frameworks/astro.md`) |
| `partial` | wiring but no records | a few steps of `setup.md`, then the loop |
| `loop` | an inbox exists | only [`references/workflows/loop/`](./feedback-mode/references/workflows/loop/) (triage loop) |
| `review` | only `review/` exists | only [`references/workflows/review/`](./feedback-mode/references/workflows/review/) (a human answers the agent's findings) |

The ideas (components and communication, the human → agent and agent → human experience, record formats, policies, slots) live in [`references/concepts/`](./feedback-mode/references/concepts/). The skill reads only the parts a step tells it to read.
Only one side is read, so unrelated instructions never enter the context.

Besides the human → agent direction, there are also tools for the agent → human direction:

| Direction | Tool | What it does |
|---|---|---|
| agent → human | **Review** | The agent writes review / check findings to `<Inbox>/review/*.md`; a human reads them as marks on the relevant part of the screen and popups (or in chat) and answers with buttons: resolved / won't fix / send as feedback / buttons the human added. Each finding carries `impact` (does it affect users) and `recommend` (a 0–10 score per button). CLI: [`scripts/review.mjs`](./feedback-mode/scripts/review.mjs) |
| human's answer → next run | **Decisions** | "Won't fix / as intended / later / policy" answers are kept in git (`.claude/feedback-decisions/`) and checked before the next run reports findings, so the same question is never asked twice. [`scripts/decisions.py`](./feedback-mode/scripts/decisions.py) |
| human → agent (an HTML the agent made) | **Static HTML feedback** | On a single-file report or checklist the agent generates, the human picks items and comments (Shift for several, quotes, drafts kept), The comments are copied together with the answers and pasted into the chat. Each comment's target is a location in the JSON embedded in the HTML |

## When to use

- You develop a web (DOM / React / Astro), desktop (Electron / Tauri), or mobile (Android Compose / Compose Multiplatform / iOS SwiftUI) app and want
  in-app feedback that carries screen, state, logs, and screenshots into a Claude Code workflow
- You want to change where feedback is stored (local files, an HTTP receiver on a dev machine, an issue tracker, cloud storage)
- Feedback has piled up in a folder and you want Claude Code to work through it with subagents
- You already have a debug menu / dev panel and want to hang the feedback entry off it
- The agent produces many findings (reviews, pre-release checks) and you want a human to read them on the relevant part of the screen and answer with a button, not in a table
- You do not want to be asked again next run about a finding you already declined
- You want people to comment directly on an HTML report the agent generated

## Design policies

- **Swap by platform and framework**: only a fixed set of slots changes per environment (entry, pick, name, block, collect, logs, capture, transport, exclude, pointer). The receiver, Sink and record format stay shared, so when a platform file exists, a new framework needs only one framework file
- **Sink abstraction**: the inbox is a `Sink` interface (`putAttachments` / `putEntry` / `list` / `read` / `archive`).
  Implementations shipped: local files, memory (tests), HTTP. Issue tracker and cloud storage are outlined only
- **Debug builds only**: wiring is removed at build time (DCE + dynamic import, `#if DEBUG`, debug source set,
  separate entrypoint, ...), with a runtime `enabled` guard as insurance, and a script greps the production artifact
- **Reuse the existing debug infrastructure**: if the app already has a debug menu / dev panel, add one entry there
  instead of creating a new entry point or guard
- **Logging is a separate task**: the feedback mode only reads logs through a `getRecentLogs` hook and attaches them

## Contents

| Path | Role |
|---|---|
| [`SKILL.md`](./feedback-mode/SKILL.md) | Overview, timing decision, list of bundled templates |
| [`references/catalog.md`](./feedback-mode/references/catalog.md) | Map of which platform and framework files to read per environment, optional-feature templates, receivers and how settings are passed, production checks |
| [`references/concepts/`](./feedback-mode/references/concepts/) | Abstract layer: `architecture.md` (components and communication, Sink contract, receiver API), `ux-to-ai.md` (human → agent behavior), `ux-to-human.md` (agent → human Review UI), `data.md` (directories, records, memos, history), `policies.md` (debug-only, existing debug infra, logging, storage choices), `adapter.md` (slots, how to add one) |
| [`references/platforms/`](./feedback-mode/references/platforms/) | Middle layer: `receiver-node.md` (receiver and Sinks on the dev machine's Node), `browser.md` (DOM and WebView, with Web optional features in `browser/`), `android.md`, `ios.md` |
| [`references/frameworks/`](./feedback-mode/references/frameworks/) | Concrete layer: `dom`, `react`, `astro`, `single-html`, `electron`, `tauri`, `compose`, `cmp`, `swiftui` |
| [`references/workflows/setup.md`](./feedback-mode/references/workflows/setup.md) | Setup steps and checklist |
| [`references/workflows/loop/`](./feedback-mode/references/workflows/loop/) | Triage loop (rules, classification, history, reporting), subagent prompts, full check, lessons |
| [`references/workflows/review/`](./feedback-mode/references/workflows/review/) | Review format / CLI / agent steps, where decisions live and their script |
| [`assets/templates/concepts/`](./feedback-mode/assets/templates/concepts/) | JSON Schema and examples of records, memos, review findings and decisions |
| [`assets/templates/platforms/`](./feedback-mode/assets/templates/platforms/) | Receiver-side core (`receiver-node/`, `receiver-node-ts/`: Sink contract, numbering, redact, record builder, file / memory / HTTP Sinks, HTTP receiver, tests) and debug-only settings for Android and iOS |
| [`assets/templates/frameworks/`](./feedback-mode/assets/templates/frameworks/) | Per-framework templates: `dom`, `astro`, `single-html`, `electron`, `compose`, `cmp`, `swiftui` |
| [`scripts/`](./feedback-mode/scripts/) | `detect.sh` (timing), `copy-core.sh` (copy core + run tests), `check-no-feedback-in-prod.sh` (grep production artifacts), `check-android-release.sh` / `check-ios-release.sh` (also check permissions and settings in release APKs / `.app`), `watch-inbox.mjs` (watch the Inbox and report or run a command for each new record), `single-html.mjs` (create a single HTML page and read / write its data; its e2e lives alongside), `review.mjs` (Review CLI), `decisions.py` (decisions) |

## Supported features by platform

| Feature | DOM | React + Vite | Astro | Electron | Tauri | Single HTML | Android (Compose) | CMP (Android, iOS, Desktop, Web) | iOS (SwiftUI) |
|---|---|---|---|---|---|---|---|---|---|
| Required flow (enter → pick → send → record saved; also, no click reaches the screen below, and the production check) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Entry point | Hotkey, or `enter()` from an existing dev panel | Same | Dev Toolbar app | Dev menu item | Hotkey | Button at the bottom right | Corner “FB” button | Same | Same |
| Transport | HTTP | HTTP | Toolbar messages | IPC | HTTP | Clipboard | HTTP | HTTP | HTTP |
| O1 Screenshot | ✅ html2canvas | ✅ html2canvas | 📝 modern-screenshot | ✅ `capturePage` | — | — | ✅ graphics layer | ✅ graphics layer | ✅ `drawHierarchy` |
| O2 Drafts | 🧩 | 🧩 | 📝 | 🧩 | 🧩 | ✅ | — | — | — |
| O3 Multi-select | — | — | 📝 | — | — | ✅ | — | — | — |
| O4 Text selection | — | — | 📝 | — | — | ✅ | — | — | — |
| O5 Whole page | — | — | 🧩 | — | — | ✅ | 🧩 | 🧩 | — |
| O6 Location hints | ✅ CSS selector | ✅ CSS selector | ✅ XPath, selector | ✅ CSS selector | ✅ CSS selector | ✅ JSON path | — | — | — |
| O7 Popover | — | — | ✅ | — | — | ✅ | — | — | — |
| O8 Phone width | — | — | ✅ | — | — | ✅ | — | — | — |
| O9 Follow the page theme | — | — | ✅ | — | — | 🧩 | — | — | — |
| O10 Memos | — | — | 📝 | — | — | — | — | — | — |
| O11 Remember options | 🧩 | 🧩 | — | 🧩 | 🧩 | — | — | — | — |

✅ template code exists and was run on that platform · 🧩 template code exists, but that feature was not run on that platform · 📝 recipe only (no code; a recipe used in real use) · — not available

CMP Desktop was not operated by hand in a window (the same screen was driven by a UI test to send a record). Physical mobile devices (USB Android, iOS) are not verified.

See [`references/concepts/ux-to-ai.md`](./feedback-mode/references/concepts/ux-to-ai.md) for what each feature does, and the top of each platform and framework file for the versions and how each platform was verified.

## Maturity and known limitations

Status is **Experimental**. Verified by tests:

- Core: `node:test` 36 passing + 1 skipped over memory / file / HTTP Sinks
- TypeScript core: vitest 32
- `review.mjs`: `node:test` 19, `decisions.py`: unittest 21, `watch-inbox.mjs`: `node:test` 8

Each adapter was verified by actually running a minimal app with the templates copied as-is.

- DOM and React 19 + Vite 7 in headless Chromium (including html2canvas screenshots)
- Astro 7 (a real Starlight site and a minimal project)
- Electron 38 (Playwright `_electron` under xvfb), Tauri 2 (tauri-driver under xvfb on Linux)
- Android Compose (emulator, API 36.1)
- Compose Multiplatform (Android emulator, iOS simulator, wasmJs in Chrome; Desktop up to sending one record from a UI test)
- iOS SwiftUI (iOS 26.2 simulator)

Physical Android (USB) and iOS devices are not verified yet. Every environment above also had its production artifact checked with `check-no-feedback-in-prod.sh`.
Only things that were actually run are included. What was verified and on which versions is written at the top of each platform and framework file. Always check the production artifact before release.
