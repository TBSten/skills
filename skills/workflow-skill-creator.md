# workflow-skill-creator

[日本語](./workflow-skill-creator.ja.md)

A Claude Code skill for building skills with large workflows.
In the skill it builds, a script drives the outer frame of the workflow the same way every time, and asks the agent only at steps that need judgment or that failed.

## Install

```sh
gh skill install tbsten/skills workflow-skill-creator
```

## Usage

Ask the AI like this:

- "Turn our release process into a skill. Keep the fixed steps in a script and let the agent only make the decisions"
- "I want an LLM to classify things in the middle of this script"
- "When the script fails, ask the agent what to do instead of just stopping"

The AI first builds a step table and gets your approval. The table lists whether each step is handled by a script or asks the agent, which values the agent may change after a failure, and the implementation language (bash, python or node).
It then creates SKILL.md with skill-creator, places the scaffold with the bundled [`scaffold.sh`](./workflow-skill-creator/scripts/build/scaffold.sh), implements the steps, and checks them with [`conformance.sh`](./workflow-skill-creator/scripts/check/conformance.sh).

## What it does

In the generated skill, the script decides the order of steps, branching, and failure handling.
The agent is only called by the script to answer, in JSON, questions that need judgment and "what now" when a step fails.
Because the script keeps control, launches the agent, and waits for its answer, the workflow does not stall when the agent goes its own way.

```mermaid
sequenceDiagram
    participant U as Calling agent
    participant W as Workflow script
    participant A as ask-command (answering agent)
    U->>W: run scripts/NAME.py or similar
    W->>W: deterministic step (list, transform)
    W->>A: question and JSON Schema
    A-->>W: answer JSON
    W->>W: validate (ask again if malformed)
    W->>W: a deterministic step fails
    W->>A: what it was doing and what the error was
    A-->>W: retry / retry_with / skip / abort / fix_workflow
    W-->>U: result JSON and exit code
```

When a step fails, the script does not exit right away. It tells the agent what it was doing and what the error was, and lets it choose one of the following.
The agent never runs arbitrary commands. The script decides which actions and values are allowed.

| action | What the script does |
|---|---|
| `retry` | Run the step again with the same values |
| `retry_with` | Run again after changing only the values the step declared changeable (params). Values are checked against a regular expression |
| `skip` | Skip the step. Only available for steps declared skippable |
| `abort` | Stop with exit code 1 |
| `fix_workflow` | Write how to fix it to `.wf/diagnosis.json` and stop with exit code 5. The caller fixes the script after the user approves |

<details>
<summary>Switching how questions are asked (<code>--ask-command</code>)</summary>

| Value | Behavior |
|---|---|
| `{CLAUDE_DEFAULT}` | Fork the calling Claude Code session and ask. Falls back to asking without context if forking is not possible |
| `{CLAUDE_NO_CONTEXT}` | Ask with a context-free `claude -p` |
| `{HUMAN}` | Ask a person in the terminal |
| `{PARENT}` | Let the calling agent answer itself. If the agent tries to end its turn before answering, a Stop hook stops it |
| `{FIXTURE:dir}` | Use `dir/{question ID}.json` as the answer (for tests) |
| Custom command | A command that reads `{PROMPT_FILE}` and writes the answer JSON to `{OUTPUT_FILE}` |

Claude presets allow only read-only tools (Read, Grep, Glob).
Answers are checked against the schema's `required`, `enum`, `pattern`, and so on; on violation the script asks again with the reason.
Questions, prompts, and answers are kept under `.wf/asks/`, and each step's result and errors under `.wf/steps/`.

</details>

<details>
<summary>Shape of the generated entry point</summary>

The body itself is the flow diagram. Between `flow:begin` and `flow:end` it lists one step per line: `step` is a step the script runs, and `ask` is a step that asks the agent.
Each step's description, the values the agent may change, and its body live in the step's file under `scripts/steps/`.

```bash
source "$(dirname "${BASH_SOURCE[0]}")/lib/wf.sh"
wf_setup "$@"

# flow:begin
step collect
if no_targets; then finish; fi   # stop here when there is no target
ask  decide
step apply
finish
# If any step fails, consult the agent with recover-{step ID} (retry / retry_with / skip / abort / fix_workflow)
# flow:end
```

```bash
# steps/collect.sh
step_collect_meta() {
  desc  "List the target Markdown files"
  param LIMIT 20 '^[0-9]+$'
}

step_collect() {
  find . -maxdepth 1 -type f -name '*.md' | sort | head -n "$WF_PARAM_LIMIT" > "$WF_WORK_DIR/targets.txt"
}

no_targets() { [ ! -s "$WF_WORK_DIR/targets.txt" ]; }
```

</details>

The spec the script must follow is in [`references/spec/workflow-cli.md`](./workflow-skill-creator/references/spec/workflow-cli.md), and how to split the steps is in [`references/design/design-guide.md`](./workflow-skill-creator/references/design/design-guide.md).

## Requirements and known limitations

- The scripts bundled with this skill run on bash and jq
- What the generated skill needs to run:
  - The bash implementation needs bash and jq
  - The python implementation needs python3 (3.9 or later). It uses only the standard library
  - The node implementation needs node (18 or later). It has no package dependencies
  - Custom commands run with `bash -o pipefail -c`, so bash is required by every implementation
- Forking the caller's session with `{CLAUDE_DEFAULT}` needs Claude Code v2.1.132 or later
- Forking rereads the whole conversation on every question, so it is slow. Prefer no-context in workflows that ask many questions
- Register the Stop hook in `.claude/settings.json` or with `claude --settings`. Use `--settings` in environments that do not read project settings, such as Claude Code in the cloud
- The three implementations pass all 25 checks in `conformance.sh` with Claude Code 2.1.334 (Linux). Using agents other than Claude Code (such as Codex) through a custom command has not been verified yet
