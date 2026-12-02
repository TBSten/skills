# workflow-skill-creator

[日本語](./workflow-skill-creator.ja.md)

A Claude Code skill for building skills with large workflows, where a script drives the workflow deterministically and asks the agent only at steps that need judgment.
Skill authoring itself is left to the skill-creator from anthropics/skills; this skill adds how to split steps, how to ask the agent, answer validation, and scaffolding and check scripts on top.

## Install

```sh
gh skill install tbsten/skills workflow-skill-creator
```

Requirements: bash and jq. Asking by forking the caller's session needs Claude Code v2.1.132 or later.

## Usage

Ask the AI like this:

- "Turn our release process into a skill. Keep the fixed steps in a script and let the agent only make the decisions"
- "I want an LLM to classify things in the middle of this script"
- "The agent does not rerun the script as instructed, so I want the CLI to control the workflow"

The AI first builds a step table (whether each step is handled by a script or asks the agent) and gets your approval.
It then creates SKILL.md with skill-creator and adds the workflow CLI with the bundled `scaffold.sh`.
Finally it implements the steps and checks them with `check-workflow-skill.sh`.

## What it does

In the generated skill, the script decides the order of steps, branching, and failure handling.
The agent is only called by the script to answer questions that need judgment, in JSON.

```mermaid
sequenceDiagram
    participant U as Calling agent
    participant W as Workflow script
    participant A as ask-command (answering agent)
    U->>W: run scripts/NAME.sh
    W->>W: deterministic step (list, transform)
    W->>A: question and JSON Schema
    A-->>W: answer JSON
    W->>W: validate (ask again if malformed)
    W->>W: deterministic step (apply)
    W-->>U: result JSON and exit code
```

The approach of "return a question, exit, and let the agent rerun with an answer" stalls when the agent does not rerun or goes its own way.
So the script keeps control, launches the agent, and waits for its answer.

### How to ask (ask-command)

The caller can switch how questions are asked with `--ask-command`.

| Value | Behavior |
|---|---|
| `{CLAUDE_DEFAULT}` | Fork the calling Claude Code session and ask. Falls back to asking without context if forking is not possible |
| `{CLAUDE_NO_CONTEXT}` | Ask with a context-free `claude -p` |
| `{HUMAN}` | Ask a person in the terminal |
| `{PARENT}` | Let the calling agent answer itself. A Stop hook keeps it from ending its turn without answering |
| `{FIXTURE:dir}` | Use `dir/{question ID}.json` as the answer (for tests) |
| Custom command | A command that reads `{PROMPT_FILE}` and writes the answer JSON to `{OUTPUT_FILE}` |

Claude presets allow only read-only tools (Read, Grep, Glob).
Answers are checked against the schema's `required` and `enum`; on violation the script asks again with the reason.
Questions, prompts, and answers are kept under `.wf/asks/`.

## Bundled files

The top level is split by kind (`references`, `scripts`, `assets`), and the level below by when it is used. There are four timings:

- `design` — when splitting the workflow into steps (Step 1)
- `build` — when placing the scaffold and implementing the steps (Step 3 to 4)
- `check` — when verifying the generated skill (Step 5)
- `maintain` — when changing this skill itself

```
workflow-skill-creator/
├── SKILL.md
├── references/
│   ├── design/
│   │   ├── design-guide.md        # How to split steps and write questions and schemas
│   │   └── approaches.md          # Why this design was chosen
│   └── build/
│       └── contract.md            # ask-command contract, presets, env vars, logs
├── scripts/
│   ├── build/scaffold.sh          # Add the workflow CLI to an existing skill, or update its lib
│   ├── check/check-workflow-skill.sh  # Check the generated files and run end to end with fixtures
│   └── maintain/test-ask-agent.sh # Tests for ask-agent.sh
├── assets/
│   └── build/                     # Files scaffold.sh copies into the generated skill
│       ├── lib/ask-agent.sh       # Library for asking, validating, and asking again
│       ├── lib/stop-pending-check.sh  # Stop hook for {PARENT}
│       └── template/              # Templates for the workflow script, the SKILL.md run section, and a schema
└── evals/                         # Test cases and trigger tests for skill-eval
```

## Verification status

Verified with Claude Code 2.1.334, bash, and jq 1.7 (Linux):

- The 17 cases in `scripts/maintain/test-ask-agent.sh` (using a fake claude and fake ask-commands)
- An end-to-end run from `scaffold.sh` to `check-workflow-skill.sh --smoke`
- `{CLAUDE_NO_CONTEXT}`, `{CLAUDE_DEFAULT}` (fork), and a custom command with the real `claude`
- With `{PARENT}`, the Stop hook blocks the end of the turn, and the workflow continues once the agent answers
- `{HUMAN}` (input from a pseudo terminal)

## Requirements and known limitations

- Using agents other than Claude Code (such as Codex) through a custom command has not been verified yet
- Forking rereads the whole conversation on every question, so it is slow. Use `--no-context` by default in workflows that ask many questions
- Register the Stop hook in `.claude/settings.json` or with `claude --settings`. Use `--settings` in environments that do not read project settings, such as Claude Code in the cloud
