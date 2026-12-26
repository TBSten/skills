# pm

[日本語](./pm.ja.md)

**A skill that diagnoses project trouble, gives advice, and creates only the documents that help you decide.**
You can start from "something is off", "we are kicking off a project", or "can we release?".
If advice alone is enough, no documents are created.

## Install

```sh
gh skill install tbsten/skills pm
```

## Usage

Write your current situation as-is after `/pm`.

```text
User: /pm I can't put my finger on it, but the project isn't running well

AI:   Diagnosis: scope additions are accepted without a clear approver or impact check, so rework keeps happening.
      iOS knowledge sits with one person, so everything stops when they are away. ...
      What you can do today: assess the impact of a request before accepting it / name one accountable person per decision ...
      I'll sort the situation out while creating:
        1. Change impact analysis — decide whether to add SNS login
        2. RACI matrix — decide who decides
        3. ADR — stop repeating the same discussion
```

```text
User: /pm We're starting a project now. The MVP scope isn't decided yet either

AI:   This spans kickoff (A) and scoping (B). I'll sort it out while creating:
        1. Project charter  2. Scope statement  3. User story map  4. Impact / effort matrix
```

## What happens

1. Grasps the situation from the conversation, git, issues, and existing documents, and returns a diagnosis and advice
2. Picks the documents needed for the decision (up to 5 as a rule) and creates them from templates
3. Fills the documents with facts. Unknown numbers or names are never guessed; they are written as `要確認: <question>`
4. Reports findings, next steps, and the list of open questions. Your answers can go straight into the documents

By default, documents go into `docs/pm/`, one file per document (change it with `--dir`).
An index by timing, `README.md`, is created alongside them.
For 6 documents such as the critical path, PERT estimate, and EVM, filling the table gets the results and diagrams written in automatically.
Creation, calculation, and checks are handled by [`scripts/pm.mjs`](./pm/scripts/pm.mjs).

## Available documents

46 documents based on the IPA Project Manager Examination syllabus Ver.7.1, arranged by the timing (A to J) when they are needed in mobile / web app development.

| Timing | Core documents | Other documents |
|---|---|---|
| A. Kick off the project | Project charter, goal tree | Stakeholder map |
| B. Define the scope | Scope statement, user story map | Requirements traceability matrix, impact / effort matrix |
| C. Plan the work | Roadmap, WBS, effort and cost estimate | Gantt chart, critical path, resource histogram, PM plan |
| D. Run the team | RACI, communication plan | Skill matrix, kanban, burndown, EVM |
| E. Prepare for risk and uncertainty | Risk register, risk matrix | Contingency plan, PoC plan |
| F. Handle changes and problems | Change impact analysis, ADR, issue log | Dependency map, decision matrix, fishbone diagram |
| G. Manage quality | Quality plan, test strategy | Quality dashboard, Pareto chart, control chart |
| H. Manage external services and vendors | Make-or-buy analysis, supplier register | RFP |
| I. Release | Release plan, Go / No-Go checklist | Compatibility matrix, operations handover |
| J. Evaluate the project | Benefits realization report, KPT | Closure report, lessons learned register |

Each document is tied to the "decision it supports", the question it can answer (e.g. what delays would hurt? → critical path).

## Choosing between related skills

- To see current bottlenecks in one diagram, use [status-board](./status-board.md)
- To manage work as tickets, use [local-ticket-system](./local-ticket-system.md)

## Requirements

- Node.js 18 or later (to run [`scripts/pm.mjs`](./pm/scripts/pm.mjs))
- `check --render` fetches `@mermaid-js/mermaid-cli` via npx on first use
