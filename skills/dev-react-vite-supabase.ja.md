# dev-react-vite-supabase

[English](./dev-react-vite-supabase.md)

React + Vite + TypeScript + Tailwind CSS v4 + shadcn/ui + TanStack Router + TanStack Query + Supabase で、新しい Web アプリ (SPA) の雛形を作るスキル。
認証・ルーティング・データアクセス層・レイアウト・テスト環境までそろった pnpm workspace のプロジェクトができ、生成直後から `pnpm test` / `pnpm build` / `pnpm lint` が通る。

## インストール

```sh
gh skill install tbsten/skills dev-react-vite-supabase
```

## 使い方

```
/dev-react-vite-supabase
```

スキルはプロジェクト名・アプリ表示名・テーマカラー・Supabase を使うかどうかを確かめる。
そのあと [`scripts/scaffold.sh`](./dev-react-vite-supabase/scripts/scaffold.sh) で雛形を置き、`pnpm test` / `pnpm build` で動作を確かめる。
Supabase を使わない場合は、AI が認証関連のコードを取り除く。

## 生成されるもの

| 分類 | 技術 |
|---|---|
| UI | React 19 + TypeScript (strict)、Tailwind CSS v4 (CSS 変数によるテーマ)、shadcn/ui |
| ルーティングとデータ | TanStack Router (型安全ルーティング + 認証ガード)、TanStack Query |
| バックエンド | Supabase (認証・データベース、省略可) |
| テスト | Vitest + Testing Library、Playwright (E2E) |
| ビルド | Vite、pnpm workspace (モノレポ構成) |

```
<project>/
├── package.json              # ワークスペースルート
├── pnpm-workspace.yaml
└── apps/web/src/
    ├── App.tsx               # プロバイダ構成 (ErrorBoundary > Query > Auth > Router)
    ├── router.tsx            # 型安全ルーティング + 認証ガード + 404/500
    ├── index.css             # Tailwind テーマ
    ├── auth/                 # Supabase 認証コンテキスト
    ├── pages/                # login / home / not-found / error
    ├── components/           # レイアウト・共通コンポーネント・shadcn/ui
    └── data/                 # データアクセス Hook (Supabase 隠蔽)
```

画面コンポーネントから Supabase を直接 import せず、データ操作はすべて `src/data/<domain>/` の Hook を通す。
詳細は [`references/data-layer-pattern.md`](./dev-react-vite-supabase/references/data-layer-pattern.md) を参照。

色は `index.css` の CSS 変数で決まる。`scaffold.sh --primary` が `--primary` と `--ring` を設定し、`--accent` などはブランドに合わせて変える。

## 前提条件

- Node.js 20+
- pnpm 9+
- ネットワークアクセス (`pnpm install` と shadcn/ui の生成に必要。ファイルを配置するだけなら、`--skip-install` を付ければ不要)
- Supabase プロジェクト (認証・DB を使う場合)
