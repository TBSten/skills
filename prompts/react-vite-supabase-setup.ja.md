# react-vite-supabase-setup プロンプト

[English](./react-vite-supabase-setup.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

認証・ルーティング・データアクセス層・レイアウト・テスト環境を備えた新規 Web アプリの雛形を、pnpm workspace のモノレポとして作るプロンプト。
スタックは React + Vite + TypeScript + Tailwind CSS v4 + shadcn/ui + TanStack Router + TanStack Query + Supabase である。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/react-vite-supabase-setup/PROMPT.md を取得して、その指示に従って実行して
```

インストールは要らない。繰り返し使うなら、スキル版の [dev-react-vite-supabase](../skills/dev-react-vite-supabase.ja.md) を `gh skill install tbsten/skills dev-react-vite-supabase` で入れる。

## 何が起きるか

1. AI がプロジェクト名・アプリ表示名・テーマカラー・Supabase の利用有無をユーザーに確認する
2. AI がこのリポジトリを sparse clone し、スキル版の [`scaffold.sh`](https://github.com/TBSten/skills/blob/main/skills/dev-react-vite-supabase/scripts/scaffold.sh) をそのまま実行する。script はファイルの配置・名前の置換・`pnpm install`・shadcn/ui コンポーネントの生成・`.env.local` の雛形の作成を一括で行う
3. `pnpm test` と `pnpm build` が通ることを確認する (`pnpm lint` も生成した直後から通る)
4. Supabase を使わない場合は、script が出すチェックリストに従って認証関連のコードを除く
5. その後、ユーザーの要件に合わせてデータアクセス Hook・テーマ変数・ページとルートを調整する

雛形の中身は [`example/`](https://github.com/TBSten/skills/tree/main/skills/dev-react-vite-supabase/example) を、データアクセス層の書き方は [`data-layer-pattern.md`](https://github.com/TBSten/skills/blob/main/skills/dev-react-vite-supabase/references/data-layer-pattern.md) を参照。
