# local-ticket-system

[日本語](./local-ticket-system.ja.md)

A skill that manages in-progress tasks, bugs and larger goals as Markdown tickets in `.local/ticket/`.
`.local/` is kept out of Git, so you can use it freely without polluting the repository history. It works with any language or framework.

## Install

```sh
gh skill install tbsten/skills local-ticket-system
```

## Usage

```
Set up the ticket system.
```

```
Create a bug ticket for the login screen going blank.
```

The first request creates `.local/ticket/` and the templates, and adds `.local/` to `.gitignore`.
After that, ask it to create, finish or postpone tickets. The AI decides the type, title and body, and the bundled scripts handle numbering and moving files.

## Ticket Types

| Type | Purpose | File name |
|------|---------|------|
| task | Work that fits in one session, tracked with a checklist | `task-{NNN}-{slug}.md` |
| bug | Record and fix of one bug, with reproduction steps and fix candidates | `bug-{NNN}-{slug}.md` |
| chapter | A higher-level goal grouping several tasks / bugs, with scope, motivation and a breakdown plan | `chapter-{slug}.md` |

Each title starts with an emoji (e.g. `✨ Add login`, `🐛 Null pointer in user lookup`), so the type is visible at a glance in a list.

## Ticket Lifecycle

Tickets move between directories as their status changes.

```
.local/ticket/
├── task-xxx-*.md / bug-xxx-*.md / chapter-*.md   # in progress
├── done/       # tasks / bugs implemented and committed
├── closed/     # tasks / bugs verified
├── archived/   # chapters whose child tickets are all finished
└── deferred/   # intentionally postponed
```

When a ticket moves to `deferred/`, fields for the reason and the trigger to reopen it are appended to the ticket.
To pick it up again, move it from `deferred/` back to `.local/ticket/`.

## Prerequisites

- A Git-managed project
