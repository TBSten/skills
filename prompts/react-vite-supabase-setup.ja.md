# react-vite-supabase-setup プロンプト

[English](./react-vite-supabase-setup.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

[dev-react-vite-supabase スキル](../skills/dev-react-vite-supabase.ja.md)を、インストールせずに 1 回だけ使えるようにしたプロンプト版。認証・ルーティング・データアクセス層・レイアウト・テスト環境を備えた新規 Web アプリの雛形を、pnpm workspace のモノレポとして作る。スタックは React + Vite + TypeScript + Tailwind CSS v4 + shadcn/ui + TanStack Router + TanStack Query + Supabase である。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/react-vite-supabase-setup/PROMPT.md を取得して、その指示に従って実行して
```

## 何をするか

プロンプトを受け取った AI が、次の順に進める。

- このリポジトリを sparse clone し、スキル一式 (scaffold script と、それだけで動く雛形の `example/`) を取得する
- プロジェクト名・アプリ表示名・テーマカラー・Supabase の利用有無をユーザーに確認する
- `scripts/scaffold.sh` をそのまま実行する。AI が手順を自分で組み直すことはしない
- script が一括で行うのは、全ファイルの配置、プロジェクト名・アプリ表示名・テーマカラーの置換、`pnpm install`、`pnpm dlx shadcn@latest add` による shadcn/ui コンポーネントの生成、`.env.local` の雛形の作成である
- `pnpm test` と `pnpm build` が通ることを確認する (`pnpm lint` も含め、生成した直後から通る)
- Supabase を使わない場合は、script が出力する ACTION_REQUIRED のチェックリストに従って認証関連のコードを除く
- その後、ユーザーの要件に合わせて調整する (データアクセス Hook、テーマ変数、ページ・ルート)

## 参照ファイル

AI はスキルをローカルにインストールする代わりに、スキルのディレクトリ全体を GitHub から sparse clone する。主に参照するファイルは次のとおり。

- [skills/dev-react-vite-supabase/scripts/scaffold.sh](https://github.com/TBSten/skills/blob/main/skills/dev-react-vite-supabase/scripts/scaffold.sh) — 雛形を作る script (セットアップ手順の SSoT)
- [skills/dev-react-vite-supabase/example/](https://github.com/TBSten/skills/tree/main/skills/dev-react-vite-supabase/example) — 自己完結の雛形一式
  - `root/`: ワークスペースルートのファイル
  - `web/`: アプリの package.json / index.html / env 雛形
  - `config/`: vite, tsconfig, eslint, vitest, playwright, shadcn `components.json`
  - `src/`: エントリポイント、認証ガード付きルーター、認証コンテキスト、ページ、レイアウト・共通コンポーネント、データアクセス Hook、`lib/` ユーティリティ、テーマ CSS、サンプルテスト
- [skills/dev-react-vite-supabase/references/data-layer-pattern.md](https://github.com/TBSten/skills/blob/main/skills/dev-react-vite-supabase/references/data-layer-pattern.md) — データアクセス層パターン (Query/Mutation Hook、クエリキー規約)

## 関連

- スキル版: [skills/dev-react-vite-supabase](../skills/dev-react-vite-supabase.ja.md) — `gh skill install tbsten/skills dev-react-vite-supabase` でインストール
