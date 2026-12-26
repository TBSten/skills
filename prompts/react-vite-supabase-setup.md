---
status: Experimental
group: Web フロントエンド
---

# react-vite-supabase-setup Prompt

[日本語](./react-vite-supabase-setup.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A prompt that scaffolds a new web application with auth, routing, a data access layer, layouts, and a test setup as a pnpm workspace monorepo.
The stack is React + Vite + TypeScript + Tailwind CSS v4 + shadcn/ui + TanStack Router + TanStack Query + Supabase.

## Run

Paste the following into Claude Code (or any coding agent):

```
Fetch https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/react-vite-supabase-setup/PROMPT.md and follow its instructions
```

No installation is needed. To use it repeatedly, install the skill version, [dev-react-vite-supabase](../skills/dev-react-vite-supabase.md), with `gh skill install tbsten/skills dev-react-vite-supabase`.

## What happens

1. The AI asks the user for the project name, app display name, theme color, and whether to use Supabase
2. The AI sparse-clones this repository and runs the skill version's [`scaffold.sh`](https://github.com/TBSten/skills/blob/main/skills/dev-react-vite-supabase/scripts/scaffold.sh) as-is. The script places the files, substitutes the names, runs `pnpm install`, generates the shadcn/ui components, and creates the `.env.local` template all at once
3. It verifies that `pnpm test` and `pnpm build` pass (`pnpm lint` also passes right after generation)
4. Without Supabase, it follows the checklist the script prints to remove the auth-related code
5. Then it adjusts the data access hooks, theme variables, pages and routes to the user's requirements

For what the template contains, see [`example/`](https://github.com/TBSten/skills/tree/main/skills/dev-react-vite-supabase/example). For how to write the data access layer, see [`data-layer-pattern.md`](https://github.com/TBSten/skills/blob/main/skills/dev-react-vite-supabase/references/data-layer-pattern.md).
