# 対応表: どの環境で何を読み、何を使うか

各層をつなぐ道標。考え方（どの環境でも同じこと）は `concepts/`、プラットフォームごとの構成は `platforms/`、フレームワークごとの実装は `frameworks/`。ここに載せるのは実際に動かして確かめた組み合わせだけ。

## 1. 環境ごとに読むもの

導入するときは、下の行の platform のファイル 1 枚とフレームワークのファイル 1 枚を読む（受け口が別プロセスなら `platforms/receiver-node.md` も）。

| フレームワーク | platform | 読むファイル | ひな形（`assets/templates/` から） | 検証状況 |
|---|---|---|---|---|
| 素の DOM（Vite・webpack） | ブラウザ | `platforms/browser.md` → `frameworks/dom.md` | `frameworks/dom/` | ヘッドレスの Chromium で通しを確認 |
| React（+ Vite） | ブラウザ | `platforms/browser.md` → `frameworks/react.md` | dom を使う | React 19 + Vite 7 で通し・スクショ・本番の検査を確認 |
| Astro | ブラウザ | `platforms/browser.md` → `frameworks/astro.md` | `frameworks/astro/` | Astro 7 の実サイトと最小プロジェクトで確認 |
| 1 枚の HTML（agent が作る） | ブラウザ（受け口なし） | `frameworks/single-html.md` | `frameworks/single-html/`（+ `scripts/single-html.mjs`） | PC・スマホ幅・保存できない状態で e2e を確認 |
| Electron | ブラウザ（renderer）+ main | `platforms/browser.md` → `frameworks/electron.md` | `frameworks/electron/` + dom | Electron 38 で通し・capturePage・asar の検査を確認 |
| Tauri | ブラウザ（WebView） | `platforms/browser.md` → `frameworks/tauri.md` | dom を使う | Tauri 2 + Vite 7（Linux）で通し・release の検査を確認 |
| Jetpack Compose | Android | `platforms/android.md` → `frameworks/compose.md` | `platforms/android/` + `frameworks/compose/` | エミュレータ（API 36.1）で通しと release の APK の検査を確認（docs だけで新しいアプリに導入する検証も通過）。別ウィンドウ（Dialog・Popup・ModalBottomSheet）の中は選べない。View（XML）の画面は未確認 |
| Compose Multiplatform | Android・iOS・Desktop・Web | 入れるターゲットの platform → `frameworks/cmp.md` | `frameworks/compose/` + `frameworks/cmp/`（Android は `platforms/android/` も） | Android エミュレータ・iOS シミュレータ・wasmJs（Chrome）・Desktop（UI テスト）で通しと本番の成果物の検査を確認（docs だけで新しいアプリに導入する検証も通過）。別ウィンドウの中は選べない |
| SwiftUI | iOS | `platforms/ios.md` → `frameworks/swiftui.md` | `platforms/ios/config/` + `frameworks/swiftui/` | iOS 26.2 シミュレータで通しと Release の `.app` の検査を確認（docs だけで新しいアプリに導入する検証も通過）。alert は選べない。実機は未確認 |

- 表に無いフレームワークでも、platform の行があればそのファイルの構成はそのまま使える（ただし未検証として扱う）。足りないのはフレームワークの層だけなので、`concepts/adapter.md` §2 の手順で作る。DOM が無い UI の型は `concepts/adapter.md` §3。
- Web の optional 機能の作り方は `platforms/browser/`（interaction・locate・memo）。

## 2. optional 機能のひな形

`concepts/ux-to-ai.md` §2 の各機能について、コードがある adapter。「作り方だけ」は Web の実アプリで動かした作り方が `platforms/browser/interaction.md` にある（コードは無い）。ひな形に無い組み合わせは、ほかの adapter の実装か作り方を移植して足す。

| # | 機能 | ひな形のコードがある adapter |
|---|---|---|
| O1 | スクリーンショット | electron（`capturePage`）・dom（html2canvas を差し込む）・android / kmp（Compose の graphics layer）・ios（`drawHierarchy`）。astro は作り方だけ（modern-screenshot） |
| O2 | 下書き | dom（メモリ）。astro は作り方だけ（`sessionStorage`） |
| O3 | 複数選択 | 作り方だけ |
| O4 | テキストの選択 | 作り方だけ |
| O5 | ページ全体・アプリ全体 | astro（page）・single-html（page） |
| O6 | 場所を一意に指す手がかり | astro（XPath・セレクタ）。ほかは作り方だけ（`platforms/browser/locate.md`） |
| O7 | popover | astro（ドラッグは作り方だけ） |
| O8 | 狭い画面 | astro |
| O9 | テーマ追従 | astro |
| O10 | メモ | 作り方だけ（`platforms/browser/memo.md`） |
| O11 | オプションの記憶 | dom（`localStorage`） |

## 3. 受け口と Transport・設定の渡し方

`concepts/architecture.md` §2 の型のどれを使うかと、`concepts/policies.md` §4 の答えをどこに写すか。

| 型 | 受け口 | Transport | 使う adapter | 設定の渡し方 |
|---|---|---|---|---|
| 別プロセス | `core/feedback-dev-server.mjs`（`platforms/receiver-node.md`） | HTTP | dom・react・tauri・Compose・CMP・SwiftUI | 環境変数 `FEEDBACK_REPO_ROOT`・`FEEDBACK_DIR`・`FEEDBACK_ATTACH_DIR`・`FEEDBACK_SCHEMA`。自前の置き場は `createHandler({ sink })` |
| ホストプロセス内 | Electron の main（`registerFeedback`。チャネル `app:feedback-save`。`assets/templates/frameworks/electron/main-feedback.mjs`） | IPC | electron | `registerFeedback({ sink: createFileSink({ repoRoot, dir, attachDir }) })`。記録の形は schema 0 で固定（問い 5 は飛ばす） |
| 開発サーバーに統合 | Astro の統合（`toolbar.on('feedback-mode:save')`。HMR の WebSocket に乗る。`assets/templates/frameworks/astro/feedback-integration.ts`） | toolbar のメッセージ | astro | `feedbackMode({ dir })`。環境変数 `FEEDBACK_DIR` があればそちらが勝つ。ひな形はスクショを撮らないので添付は無い（問い 3 は飛ばす）。記録の形は schema 1 で固定（問い 5 は飛ばす） |
| 受け口なし | 無い | クリップボード | single-html | 選ばない（ブラウザに溜めてクリップボードで渡す） |

## 4. 本番の成果物の検査

| 対象 | script |
|---|---|
| 汎用（grep） | `scripts/check-no-feedback-in-prod.sh` |
| Astro の dist | `assets/templates/frameworks/astro/check-no-dev-tools-in-dist.sh` |
| Android の release APK | `scripts/check-android-release.sh` |
| iOS の Release `.app` | `scripts/check-ios-release.sh` |
