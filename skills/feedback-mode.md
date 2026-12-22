# feedback-mode

[日本語](./feedback-mode.ja.md)

Build a **debug-only feedback mode** into your app, and let Claude Code triage the feedback it collects.
Pick a UI part in the running app and write a comment, and a record with the screen, state, logs and a screenshot lands in an inbox.

[![Demo: picking a heading on an Astro docs site and sending a comment](./feedback-mode-demo.gif)](./feedback-mode-demo.mp4)

Picking a heading on an Astro docs site, writing a comment and sending it (about 50 s; [video (mp4)](./feedback-mode-demo.mp4)).

## Install

```sh
gh skill install tbsten/skills feedback-mode
```

## Usage

Ask Claude Code like this. The skill decides what to do from your request and from whether an inbox and wiring already exist.

| Example request | What happens |
|---|---|
| "Add feedback mode to my app" | **setup**: wires in the entry, part picking and transport for your environment. You choose how to store records (where, attachments, whether to keep them in git, record format) along the way |
| "Process the feedback inbox", "Watch the feedback inbox" | **loop**: splits records into implement / investigate / design work for subagents, archives the handled ones, and reports |
| "Change where feedback is stored" | Swaps the storage (local files, an HTTP receiver on a dev machine, an issue tracker, cloud storage) |
| "Show review findings to a human" | **Review**: shows the agent's findings as marks and popups on the relevant part of the screen, and a human answers with buttons |
| "Don't ask me again about findings I declined" | **Decisions**: keeps the human's answers in git, and the next run checks them before reporting findings |
| "Let people comment on the HTML report" | Lets a human pick items in a single HTML page the agent made, comment, and paste the comments back into the chat |

## What happens

### Collecting and triaging feedback

1. A person enters feedback mode in the app, picks a part and writes a comment
2. The app attaches context (which part, the screen state, recent logs, a screenshot with the selected part outlined) and stores **one record per feedback** in the inbox
3. Claude Code reads the inbox, hands the records to subagents, archives the handled ones, and reports

If the app already has a debug menu or dev panel, the skill adds one entry there instead of creating a new entry point.

### Handing things back from the agent to a human

Besides the human → agent direction, there are also tools for the agent → human direction.

| Tool | What it does |
|---|---|
| **Review** | The agent writes review / check findings to `<Inbox>/review/*.md`. A human reads them as marks and popups on the screen (or in chat) and answers: resolved / won't fix / send as feedback / buttons the human added. CLI: [`scripts/review.mjs`](./feedback-mode/scripts/review.mjs) |
| **Decisions** | "Won't fix / as intended / later / policy" answers are kept in git (`.claude/feedback-decisions/`), so the same question is never asked twice. [`scripts/decisions.py`](./feedback-mode/scripts/decisions.py) |
| **Static HTML feedback** | On a single-file report or checklist the agent generates, a human picks items and comments. The comments are copied together with the answers and pasted into the chat |

## Supported environments

| Environment | Entry point | Transport | Screenshot |
|---|---|---|---|
| DOM | Hotkey, or `enter()` from an existing dev panel | HTTP | ✅ html2canvas |
| React + Vite | Same | HTTP | ✅ html2canvas |
| Astro | Dev Toolbar app | Toolbar messages | 📝 modern-screenshot |
| Electron | Dev menu item | IPC | ✅ `capturePage` |
| Tauri | Hotkey | HTTP | — |
| Single HTML | Button at the bottom right | Clipboard | — |
| Android (Compose) | Corner “FB” button | HTTP | ✅ graphics layer |
| CMP (Android, iOS, Desktop, Web) | Same | HTTP | ✅ graphics layer |
| iOS (SwiftUI) | Same | HTTP | ✅ `drawHierarchy` |

✅ template code exists and was run on that platform · 🧩 template code exists, but that feature was not run on that platform · 📝 recipe only (no code) · — not available

Every environment was run through the required flow (enter → pick → send → record saved; also, no click reaches the screen below, and the production check).
The versions and how each environment was verified are written at the top of each platform and framework file.

<details><summary>Optional features by environment</summary>

| Feature | DOM | React + Vite | Astro | Electron | Tauri | Single HTML | Android (Compose) | CMP | iOS (SwiftUI) |
|---|---|---|---|---|---|---|---|---|---|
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

See [`references/concepts/ux-to-ai.md`](./feedback-mode/references/concepts/ux-to-ai.md) for what each feature does.

</details>

The map of which files to read per environment is [`references/catalog.md`](./feedback-mode/references/catalog.md), and the overview is [`SKILL.md`](./feedback-mode/SKILL.md).

## Requirements and limitations

- Status is **Experimental**
- Never shipped in production builds. Wiring is removed at build time (DCE + dynamic import, `#if DEBUG`, debug source set, separate entrypoint, ...), with a runtime `enabled` guard as insurance. Always check the production artifact with [`scripts/check-no-feedback-in-prod.sh`](./feedback-mode/scripts/check-no-feedback-in-prod.sh) before release
- It does not build a logging system. It only reads logs through a `getRecentLogs` hook and attaches them
- Bundled Sinks: local files, memory (tests), HTTP. Issue tracker and cloud storage are outlined only
- Physical Android (USB) and iOS devices are not verified. CMP Desktop was not operated by hand in a window (the same screen was driven by a UI test to send a record)
