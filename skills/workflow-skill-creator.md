# workflow-skill-creator

[日本語](./workflow-skill-creator.ja.md)

A Claude Code skill for building skills with large workflows.
In the skill it builds, a script drives the outer frame of the workflow the same way every time, and asks the agent only at steps that need judgment or that failed.
What the workflow script must follow is written as a language-independent spec, and the skill ships bash, python, and node implementations plus a check that verifies the spec from outside the CLI.
Skill authoring itself is left to the skill-creator from anthropics/skills.

## Install

```sh
gh skill install tbsten/skills workflow-skill-creator
```

Requirements: the scripts bundled with this skill run on bash and jq. What the generated skill needs depends on the language.

- The bash implementation needs bash and jq
- The python implementation needs python3 (3.9 or later). It uses only the standard library
- The node implementation needs node (18 or later). It has no package dependencies

Forking the caller's session when asking the agent (`{CLAUDE_DEFAULT}`, described below) needs Claude Code v2.1.132 or later.

## Usage

Ask the AI like this:

- "Turn our release process into a skill. Keep the fixed steps in a script and let the agent only make the decisions"
- "I want an LLM to classify things in the middle of this script"
- "When the script fails, ask the agent what to do instead of just stopping"

The AI first builds a step table and gets your approval. The table has three things.

- Whether each step is handled by a script or asks the agent
- Which values the agent may change after a failure
- The implementation language

It then creates SKILL.md with skill-creator and places the workflow CLI scaffold with the bundled `scaffold.sh`.
Finally it implements the steps and checks them with `conformance.sh`.

## What it does

In the generated skill, the script decides the order of steps, branching, and failure handling.
The agent is only called by the script to answer, in JSON, questions that need judgment and "what now" when a step fails.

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

With the approach of "return a question, exit, and let the agent rerun with an answer", the workflow stalls there when the agent does not rerun or goes its own way without the script.
So the script keeps control, launches the agent, and waits for its answer.

### How to ask (ask-command)

The caller can switch how questions are asked with `--ask-command`.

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

### Asking for help when a step fails

When a step fails, the script does not exit right away. It tells the agent what it was doing and what the error was, and lets it choose one of the following.

| action | What the script does |
|---|---|
| `retry` | Run the step again with the same values |
| `retry_with` | Run again after changing only the values the step declared changeable (params). Values are checked against a regular expression |
| `skip` | Skip the step. Only available for steps declared skippable |
| `abort` | Stop with exit code 1 |
| `fix_workflow` | Write how to fix it to `.wf/diagnosis.json` and stop with exit code 5. The caller fixes the script after the user approves |

The agent never runs arbitrary commands. The script decides which actions and values are allowed.

### Entry point

The entry point file is meant to show the whole workflow at a glance.
Its leading comment holds a flow diagram of the whole workflow, and its body only calls the steps in order.
Step bodies and utilities live in `scripts/steps/`.

```python
"""
flow:begin
  collect (script: list the target Markdown files)
    └─▶ decide (ask: decide-example ─ pick one file to tidy up first)
          └─▶ apply (script: report the chosen file)

  If any step fails, consult the agent with recover-{step}
    ─▶ retry / retry_with (change params) / skip / abort (exit 1) / fix_workflow (exit 5)
flow:end
"""
wf.setup(description="demo-flow")

wf.step("collect", collect.run, desc="List the target Markdown files", params={"BASE": ("main", r"^[A-Za-z0-9/_.-]+$")})
wf.step("decide", decide.run, desc="Let the agent pick a file")
result = wf.step("apply", apply.run, desc="Report the chosen file")

wf.done(result)
```

## Bundled files

The top level is split by kind (`references`, `scripts`, `impl`), and the level below `references` and `scripts` by when it is used. There are four timings, and Step is the step number in SKILL.md:

- `design` — when splitting the workflow into steps (Step 1)
- `spec` and `build` — when placing the scaffold and implementing the steps (Step 3 to 4)
- `check` — when verifying the generated skill (Step 5)
- `maintain` — when changing this skill itself

```
workflow-skill-creator/
├── SKILL.md
├── references/
│   ├── design/
│   │   ├── design-guide.md        # How to split steps, plan failure handling, and pick a language
│   │   └── approaches.md          # Why this design was chosen
│   └── spec/
│       └── workflow-cli.md        # Language-independent spec (MUST / SHOULD)
├── scripts/
│   ├── build/scaffold.sh          # Add the workflow CLI scaffold to an existing skill, or update its lib
│   ├── check/conformance.sh       # Check from outside the CLI that it follows the spec
│   └── maintain/check-impls.sh    # Run conformance against every language implementation
├── impl/                          # Implementations scaffold.sh copies into the generated skill
│   ├── bash/                      # lib/wf.sh, entry point and steps templates, unit tests
│   ├── python/                    # lib/wf.py, entry point and steps templates
│   ├── node/                      # lib/wf.mjs, entry point and steps templates
│   └── shared/                    # Stop hook, the SKILL.md run section, and a schema example
└── evals/                         # Test cases and trigger tests for skill-eval
```

## Verification status

Verified with Claude Code 2.1.334, bash 5, jq 1.7, Python 3.13, and Node.js 22 (Linux):

- The bash, python, and node implementations pass all 24 checks in `conformance.sh`
- The 17 unit tests for the bash library pass
- With the real `claude`, in all three implementations the forked answerer answers with the caller's conversation in mind
- When a step fails on a branch name that does not exist, the agent picks `retry_with` with the correct branch name and the workflow finishes (all three)
- When a step crashes on a bug in the script, the agent picks `fix_workflow` and the workflow stops with exit code 5 and a suggested fix (all three)
- The python and node versions run without jq
- With `{PARENT}`, the Stop hook blocks the end of the turn (bash implementation)
- With `{HUMAN}`, answers can be typed in a pseudo terminal (bash implementation)

## Requirements and known limitations

- Using agents other than Claude Code (such as Codex) through a custom command has not been verified yet
- Custom commands run with `bash -o pipefail -c`, so bash is required by every implementation
- Forking rereads the whole conversation on every question, so it is slow. Prefer no-context in workflows that ask many questions
- Register the Stop hook in `.claude/settings.json` or with `claude --settings`. Use `--settings` in environments that do not read project settings, such as Claude Code in the cloud
