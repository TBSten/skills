# dev-react-vite-supabase

[English](./dev-react-vite-supabase.md)

新しい Web アプリの雛形を作るスキル。スタックは React + Vite + TypeScript + Tailwind CSS v4 + shadcn/ui + TanStack Router + TanStack Query + Supabase である。

## インストール

```sh
gh skill install tbsten/skills dev-react-vite-supabase
```

## 概要

次の技術スタックで SPA を作るための、一式そろったプロジェクト雛形を用意する。

- **React 19** + TypeScript (strict モード)
- **Vite** (ビルドツール、`@` パスエイリアス)
- **Tailwind CSS v4** (CSS 変数によるテーマ)
- **shadcn/ui** (Radix UI ベースで、アクセシビリティに配慮したコンポーネント)
- **TanStack Router** (型安全ルーティング + 認証ガード)
- **TanStack Query** (サーバー状態管理)
- **Supabase** (認証・データベース、省略可)
- **Vitest** + Testing Library (単体テスト)
- **Playwright** (E2E テスト)
- **pnpm workspace** (モノレポ構成)

セットアップの手順は [`scripts/scaffold.sh`](./dev-react-vite-supabase/scripts/scaffold.sh) に一本化している (SSoT)。
script は 1 回の実行で、次のことをすべて行う。同じ入力なら毎回同じ結果になる。

- 自己完結した [`example/`](./dev-react-vite-supabase/example/) の全ファイルの配置 (雛形はそのままでコンパイルが通る)
- プロジェクト名・アプリ表示名・プライマリカラーの置換
- `pnpm install` と shadcn/ui コンポーネントの生成
- `.env.local` 雛形の作成

AI は手順を自分で組み直さず、script をそのまま実行する。

```sh
scripts/scaffold.sh --name <project> --app-name "<アプリ名>" --primary "#RRGGBB"
# + --dest <dir> / --no-supabase / --skip-install / --dry-run / --force
```

## 生成されるファイル構成

```
<project>/
├── package.json              # ワークスペースルート
├── pnpm-workspace.yaml
├── .gitignore
└── apps/web/
    ├── 設定ファイル群         # vite, vitest, tsconfig, eslint, shadcn, playwright
    ├── index.html
    ├── .env.local(.example)
    └── src/
        ├── main.tsx          # エントリポイント (グローバルエラーハンドラ)
        ├── App.tsx           # プロバイダ構成 (ErrorBoundary > Query > Auth > Router)
        ├── router.tsx        # 型安全ルーティング + 認証ガード + 404/500
        ├── index.css         # Tailwind テーマ (カスタマイズ可能)
        ├── auth/             # Supabase 認証コンテキスト
        ├── pages/            # login / home / not-found / error
        ├── components/       # レイアウト・共通コンポーネント・shadcn/ui
        ├── data/             # データアクセス Hook (Supabase 隠蔽)
        ├── lib/              # ユーティリティ (query-client, logger, toast 等)
        └── hooks/            # 汎用 Hook (useDebounce 等)
```

スキャフォールド直後から `pnpm test` / `pnpm build` / `pnpm lint` がすべて通る。

## 主要パターン

### データアクセス層

画面コンポーネントから Supabase を直接 import しない。データ操作はすべて `src/data/<domain>/` の Hook を通す (サンプル: `use-login.ts`, `use-user-profile.ts`)。詳細は [`references/data-layer-pattern.md`](./dev-react-vite-supabase/references/data-layer-pattern.md) を参照。

### 認証フロー

1. `AuthProvider` がマウント時にセッション復元
2. ルーターの `beforeLoad` で未認証ユーザーを `/login` へリダイレクト
3. 認証済みルートは `AppLayout` 内でレンダリング

### テーマ

`index.css` の CSS 変数でカラースキーム全体を制御する。`scaffold.sh --primary` が `--primary` と `--ring` を設定する。`--accent` などはブランドに合わせて変更する。

## 前提条件

- Node.js 20+
- pnpm 9+
- ネットワークアクセス (`pnpm install` と shadcn/ui の生成に必要。ファイルを配置するだけなら、`--skip-install` を付ければ不要)
- Supabase プロジェクト (認証・DB を使う場合)

## 使い方

```
/dev-react-vite-supabase
```

スキルはプロジェクト名・アプリ表示名・テーマカラー・Supabase を使うかどうかを確認したあと、[`scripts/scaffold.sh`](./dev-react-vite-supabase/scripts/scaffold.sh) を実行し、`pnpm test` / `pnpm build` で動作を確かめる。Supabase を使わない場合、script は ACTION_REQUIRED を出力し、それを受けて AI が認証関連のコードを取り除く。
