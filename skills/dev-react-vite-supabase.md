# dev-react-vite-supabase

[日本語](./dev-react-vite-supabase.ja.md)

A skill that scaffolds a new web application (SPA) with React + Vite + TypeScript + Tailwind CSS v4 + shadcn/ui + TanStack Router + TanStack Query + Supabase.
It produces a pnpm workspace project with auth, routing, a data access layer, layouts and a test setup, and `pnpm test` / `pnpm build` / `pnpm lint` pass right after generation.

## Install

```sh
gh skill install tbsten/skills dev-react-vite-supabase
```

## Usage

```
/dev-react-vite-supabase
```

The skill asks for the project name, app display name, theme color, and whether to use Supabase.
It then places the scaffold with [`scripts/scaffold.sh`](./dev-react-vite-supabase/scripts/scaffold.sh) and verifies it with `pnpm test` / `pnpm build`.
Without Supabase, the AI removes the auth-related code.

## What Gets Generated

| Area | Technology |
|---|---|
| UI | React 19 + TypeScript (strict), Tailwind CSS v4 (theming via CSS variables), shadcn/ui |
| Routing and data | TanStack Router (type-safe routing + auth guards), TanStack Query |
| Backend | Supabase (auth and database, optional) |
| Testing | Vitest + Testing Library, Playwright (E2E) |
| Build | Vite, pnpm workspace (monorepo) |

```
<project>/
├── package.json              # Workspace root
├── pnpm-workspace.yaml
└── apps/web/src/
    ├── App.tsx               # Provider composition (ErrorBoundary > Query > Auth > Router)
    ├── router.tsx            # Type-safe routing + auth guards + 404/500
    ├── index.css             # Tailwind theme
    ├── auth/                 # Supabase auth context
    ├── pages/                # login / home / not-found / error
    ├── components/           # Layouts, shared components, shadcn/ui
    └── data/                 # Data access hooks (hide Supabase)
```

Screen components never import Supabase directly. All data operations go through hooks in `src/data/<domain>/`.
See [`references/data-layer-pattern.md`](./dev-react-vite-supabase/references/data-layer-pattern.md) for details.

Colors come from CSS variables in `index.css`. `scaffold.sh --primary` sets `--primary` and `--ring`. Change `--accent` and the rest to match your brand.

## Prerequisites

- Node.js 20+
- pnpm 9+
- Network access (needed for `pnpm install` and shadcn/ui generation; not needed with `--skip-install` if you only place the files)
- Supabase project (if using auth/database)
