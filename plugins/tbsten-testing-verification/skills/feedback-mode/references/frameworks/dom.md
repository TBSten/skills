# framework / 素の DOM（Vite・webpack・WebView の画面側）

検証状況: ヘッドレスのブラウザで「ホバー → クリック → 吹き出し → 送信 → 置き場に記録ができる・下の要素にクリックが届かない・Esc で出る・`enabled` を渡さないと何もしない」を確認。React + Vite の構成で html2canvas のスクショ（ウィンドウ全体に選んだ要素の枠・要素の周り）も確認（`react.md`）。
ひな形: `assets/templates/frameworks/dom/`（`feedback-mode.js` 本体・`feedback-entry.dev.js` 開発ビルドの入口・`log-buffer.example.js` 暫定のログ）。受け口は `core/feedback-dev-server.mjs`。
React・Electron・Tauri の画面側もこれを使う（`react.md`・`electron.md`・`tauri.md`）。**先に `references/platforms/browser.md` を読む**（部品の選び方・受け口への届かせ方・本番のバンドルから外す仕組み）。

## 差し込み口

`installFeedbackMode(opts)` の引数がそのまま差し込み口。

| 差し込み口 | 埋め方 |
|---|---|
| `entry` | **既存の debug menu・dev panel があれば、その項目から返り値の `enter()` を呼ぶだけにし、`hotkey: () => false` で既定のホットキーを切る**（入口を増やさない。`references/concepts/policies.md` §2）。基盤が無いときだけ既定のホットキー Alt+Shift+F（`e.code` で判定）か FAB を使う |
| `pick` / `block` | 組み込み（全面オーバーレイ + `elementsFromPoint` + window の capture）。iframe の中は選べない |
| `name` | `data-fb="画面/部品"` を付ける |
| `collect` | `getScreen`（既定: `location.pathname`）・`getView`（store の状態から）・`stateOf(el)`・`getEnv` |
| `logs` | `getRecentLogs`・`logEvent` |
| `capture` | 既定は `window.html2canvas` があれば使う（無ければ撮らない）。差し替えは `opts.capture`（例: `modern-screenshot`。作り方は `references/platforms/browser/interaction.md` §5）。CSS の一部・クロスオリジン画像・canvas・video は崩れる |
| `transport` | `httpTransport(import.meta.env.VITE_FEEDBACK_ENDPOINT, { headers: { 'x-feedback-token': … } })`。受け口は別プロセスの `node core/feedback-dev-server.mjs`（`FEEDBACK_REPO_ROOT` を導入先に） |
| `pointer` | `opts.pointer` |

`opts.enabled === true` でなければ何もしない（保険）。`transport` は必須で、既定の URL は持たない。

## 本番から外す

`references/platforms/browser.md` §3 のとおり（入口は `feedback-entry.dev.js` の形で、開発ビルドだけで評価される動的 import の中から読む）。

## この環境の注意

- popover・スマホ幅・複数選択・下書きなどの作り方は `references/platforms/browser/interaction.md`、場所の手がかりは `references/platforms/browser/locate.md`。
