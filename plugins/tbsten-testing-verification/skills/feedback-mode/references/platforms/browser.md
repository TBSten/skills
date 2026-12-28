# platform / ブラウザ（DOM・WebView）

画面が DOM で描かれるならフレームワーク（素の DOM・React・Astro・Electron や Tauri の WebView など）に依らず同じになる構成: 部品の選び方・受け口への届かせ方・本番のバンドルから外す仕組み。各フレームワークでの入れ方はフレームワークのファイル（`references/catalog.md` §1）。

検証状況: 素の DOM・React 19 + Vite 7・Astro 7・Electron 38・Tauri 2（WebKitGTK）で、下の構成を確かめた（それぞれのフレームワークのファイルの冒頭）。Vue・Svelte・Next.js などほかのフレームワークは未検証。

## 1. 画面側の型

| 差し込み口 | ブラウザでの型 |
|---|---|
| `pick` | ポインタの位置の要素を `document.elementsFromPoint` で引く。モードの UI は除く。iframe の中は選べない |
| `block` | 全面の透明オーバーレイ + window の capture で click・key・focus を止める（`references/concepts/ux-to-ai.md` §3.3。作り方は `browser/interaction.md` §9） |
| `name` | 要素に `data-fb="画面/部品"` を付ける |
| `capture` | DOM を絵にするライブラリ（html2canvas・modern-screenshot）を開発時だけ動的 import する。CSS の一部・クロスオリジン画像・canvas・video は崩れる。作り方は `browser/interaction.md` §5 |
| `transport` | 開発機の HTTP の受け口（`references/platforms/receiver-node.md`）に `fetch`。ホストプロセスや開発サーバーが受け口を持つフレームワーク（Electron・Astro）はそちらを使う |

## 2. 受け口に届かせる

- 受け口は別オリジン（`http://127.0.0.1:7373`）。受け口は Origin が localhost 系のときだけ答える（`references/concepts/architecture.md` §6）。開発サーバーを `--host` で LAN に出してスマホから開くときは、受け口も作業中だけ LAN に出してトークンを必須にする。
- CSP を設定しているアプリは、開発時だけ `connect-src` に受け口を足す（本番の設定に書かない）。

## 3. 本番のバンドルから外す

- 入口は開発ビルドだけで評価される動的 import の中から読む。
  - Vite / Rollup: `if (import.meta.env.DEV) import('./feedback-entry.dev.js').then((m) => m.start())`
  - webpack / esbuild: `if (process.env.NODE_ENV !== 'production') …`
- **静的 import にしない**（本番のバンドルに残る）。スクショのライブラリは devDependencies にして、動的 import の先でだけ読む。バンドルしない画面では import の行が残るので、この形は使えない。
- 送信先は `.env.development` だけ（`.env.production` に書かない）。
- 確かめる: `npm run build && bash "${CLAUDE_SKILL_DIR}/scripts/check-no-feedback-in-prod.sh" dist`、`npm ls --omit=dev <スクショのライブラリ>` が空。

## 4. 既存の基盤を探す

| 基盤 | 探すもの |
|---|---|
| デバッグ基盤 | dev toolbar（フレームワーク付属・内製）・Storybook の addon・`?debug=1`・`window.__DEV_TOOLS__` のような内製の口 |
| ログ基盤 | アプリの logger のバッファ・Sentry の breadcrumb。無ければ差し込み口だけ置く（暫定の console のフックは `assets/templates/frameworks/dom/log-buffer.example.js`。本番に持ち込まない） |

## 5. optional 機能の作り方

`references/concepts/ux-to-ai.md` §2・§3 の振る舞いを、DOM でどう作るか。実サイトで動かした作り方で、コードがあるのは `references/catalog.md` §2 の adapter だけ。

| ファイル | 中身 |
|---|---|
| `browser/interaction.md` | popover・モードの外の入口（テキスト選択 + 右クリック）・ページ全体・スマホのブラウザ・スクショ・複数選択・ドラッグ・下書き・モード中のキー・テーマ追従・E2E |
| `browser/locate.md` | 場所を一意に指す手がかり（XPath・CSS セレクタ・テキストフラグメント・ソースの行） |
| `browser/memo.md` | ページと箇所ごとの継続メモ |

## 6. この環境の注意

- 認証が要る画面・個人情報が写る画面では、送る前のプレビューや要素の伏せ字を検討する。
