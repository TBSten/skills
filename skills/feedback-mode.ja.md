# feedback-mode

[English](./feedback-mode.md)

アプリに **debug ビルド限定のフィードバックモード** を組み込み、溜まったフィードバックを Claude Code に消化させる。

[![デモ: Astro の docs サイトで見出しを選んでコメントを送る](./feedback-mode-demo.gif)](./feedback-mode-demo.mp4)

Astro の docs サイトで、見出しを選んでコメントを書いて送るまで（約 50 秒。[動画（mp4）](./feedback-mode-demo.mp4)）。

## インストール

```sh
gh skill install tbsten/skills feedback-mode
```

## 概要

フィードバックモードでは、動いているアプリ上で画面の部品を選んでコメントを書く。アプリが文脈（どの部品か・画面の状態・直近のログ・
選んだ部品を枠で囲んだスクリーンショット）を自動で付けて、**1 件 = 1 記録**としてフィードバック置き場（Inbox）に保存する。
Claude Code は置き場を読み、記録を実装・調査・設計に振り分けてサブエージェントに任せ、対応済みの記録を archive して報告する。

references と assets/templates は **共有したい内容のレイヤー** で分けた。どの環境でも同じ考え方（`concepts/`）、フレームワークに依らないプラットフォームごとの構成（`platforms/`）、フレームワークごとの実装（`frameworks/`）を、同じファイルに混ぜない。各層をつなぐ対応表が [`references/catalog.md`](./feedback-mode/references/catalog.md) である。スキルは起動時に、置き場や配線の有無から今どの段階かを判定し（[`scripts/detect.sh`](./feedback-mode/scripts/detect.sh)）、その段階の手順（[`references/workflows/`](./feedback-mode/references/workflows/)）の入口だけを読む。

| 判定 | 状況 | 読むもの |
|---|---|---|
| `setup` | 置き場も配線も無い | [`references/workflows/setup.md`](./feedback-mode/references/workflows/setup.md) と、platform のファイル・フレームワークのファイル **1 枚ずつ**（例: `platforms/browser.md` と `frameworks/astro.md`） |
| `partial` | 配線はあるが記録が無い | `setup.md` の一部の手順 → loop |
| `loop` | 置き場がある | [`references/workflows/loop/`](./feedback-mode/references/workflows/loop/)（消化ループ）だけ |
| `review` | `review/` だけがある | [`references/workflows/review/`](./feedback-mode/references/workflows/review/)（agent の指摘を人に答えてもらう側）だけ |

考え方（構成と通信・人 → agent / agent → 人の体験・記録の形・方針・差し込み口）は [`references/concepts/`](./feedback-mode/references/concepts/) にある。スキルは、手順が参照するよう指示した箇所だけを読む。
必要なところしか読まないので、関係のない指示がコンテキストに入らない。

人から agent への向きだけでなく、agent から人への向きの道具もある。

| 向き | 道具 | 中身 |
|---|---|---|
| agent → 人 | **Review** | agent がレビュー・チェックで見つけた指摘を `<Inbox>/review/*.md` に書き、人は画面上の該当箇所に付く印と popup（またはチャット）で指摘を読み、「解決済みにする / 直さない / 直してもらう / 人が足した選択肢」で答える。指摘には `impact`（ユーザー影響の有無）と `recommend`（ボタンごとの推奨度）を付ける。cli は [`scripts/review.mjs`](./feedback-mode/scripts/review.mjs) |
| 人の答え → 次の回 | **判断の記録** | 「直さない・このまま・後で・方針」を git の `.claude/feedback-decisions/` に溜め、次の回はその記録と照らし合わせてから指摘を出す（同じことを二度聞かない）。[`scripts/decisions.py`](./feedback-mode/scripts/decisions.py) |
| 人 → agent（agent が作った HTML） | **静的な HTML のフィードバック** | agent が作る 1 枚のレポート・チェックリストに、人が項目を選んでコメントする（Shift で複数選択・引用・書きかけの保持ができる）。コメントは回答とまとめてコピーし、チャットに貼る。コメントの宛先は、HTML に埋め込んだ JSON の中の場所で表す |

## 使うべきタイミング

- 画面・状態・ログ・スクリーンショット付きのフィードバックを Claude Code の作業に流したい。対象は Web（DOM・React・Astro）・Desktop（Electron / Tauri）・モバイル（Android の Compose・Compose Multiplatform・iOS の SwiftUI）のアプリ
- フィードバックの保存先（ローカルのファイル・開発機への HTTP 受け口・Issue トラッカー・クラウドストレージ）を変えたい
- フォルダに溜まったフィードバックを、サブエージェントで一通り対応させたい
- すでに debug menu・開発者向け画面があり、そこにフィードバックの入口を足したい
- agent の指摘（レビュー・リリース前チェック）が多く、表ではなく画面上の該当箇所で人に読んでもらい、ボタンで答えてもらいたい
- 前の回に「直さない」と答えた指摘を、次の回に聞き直されたくない
- agent が作る HTML のレポートに、人がその場でコメントして返せるようにしたい

## 設計方針

- **プラットフォームとフレームワークで差し替え**: 環境で変わるのは決まった差し込み口（入口・部品の選択・名前・操作を止める・文脈・ログ・スクショ・送り方・本番除外・Agent への案内）だけ。受け口・Sink・記録の形は共通なので、platform のファイルがあれば、新しいフレームワークにはフレームワークのファイルを 1 つ書くだけで対応できる
- **Sink による抽象化**: 置き場を `Sink` インターフェース（`putAttachments` / `putEntry` / `list` / `read` / `archive`）にした。
  同梱の実装はローカルのファイル・メモリ（テスト用）・HTTP。Issue トラッカー・クラウドストレージは概要のみ
- **debug ビルド限定**: 配線はビルド時に消す（DCE + 動的 import、`#if DEBUG`、debug source set、別 entrypoint など）。実行時の `enabled` は保険で、
  本番成果物を script で grep して確認する
- **既存のデバッグ基盤に乗る**: debug menu・dev panel があれば、新しい入口やガードを作らず、そこに 1 項目足す
- **ログ基盤は別タスク**: フィードバックモードは `getRecentLogs` の差し込み口からログを読んで添付するだけ

## 同梱物

| パス | 役割 |
|---|---|
| [`SKILL.md`](./feedback-mode/SKILL.md) | 全体像・タイミングの判定・同梱テンプレートの一覧 |
| [`references/catalog.md`](./feedback-mode/references/catalog.md) | 環境ごとに読む platform とフレームワークのファイル・optional のひな形・受け口と設定の渡し方・本番の検査の対応表 |
| [`references/concepts/`](./feedback-mode/references/concepts/) | 抽象の層: `architecture.md`（部品と通信・Sink の契約・受け口の API）・`ux-to-ai.md`（人 → agent の振る舞い）・`ux-to-human.md`（agent → 人の Review の UI）・`data.md`（ディレクトリ・記録・メモ・履歴）・`policies.md`（debug 限定・既存のデバッグ基盤・ログ・保存方法）・`adapter.md`（差し込み口・作り方） |
| [`references/platforms/`](./feedback-mode/references/platforms/) | 中間の層: `receiver-node.md`（開発機の Node で動く受け口と Sink）・`browser.md`（DOM・WebView。`browser/` に Web の optional 機能の作り方）・`android.md`・`ios.md` |
| [`references/frameworks/`](./feedback-mode/references/frameworks/) | 具体の層: `dom`・`react`・`astro`・`single-html`・`electron`・`tauri`・`compose`・`cmp`・`swiftui` |
| [`references/workflows/setup.md`](./feedback-mode/references/workflows/setup.md) | 導入の手順・チェックリスト |
| [`references/workflows/loop/`](./feedback-mode/references/workflows/loop/) | 消化ループ（運用ルール・分類・履歴・報告）・サブエージェントのプロンプト・全体チェック・落とし穴 |
| [`references/workflows/review/`](./feedback-mode/references/workflows/review/) | Review の形・cli・agent の手順、判断の記録の置き場と script |
| [`assets/templates/concepts/`](./feedback-mode/assets/templates/concepts/) | 記録・メモ・Review の指摘・判断の JSON スキーマと例 |
| [`assets/templates/platforms/`](./feedback-mode/assets/templates/platforms/) | 受け口側のコア（`receiver-node/`・`receiver-node-ts/`: Sink の契約・採番・redact・記録の組み立て・ファイル / メモリ / HTTP の Sink・HTTP の受け口・テスト）と、Android・iOS の debug だけの設定 |
| [`assets/templates/frameworks/`](./feedback-mode/assets/templates/frameworks/) | フレームワークごとのひな形: `dom`・`astro`・`single-html`・`electron`・`compose`・`cmp`・`swiftui` |
| [`scripts/`](./feedback-mode/scripts/) | `detect.sh`（タイミングの判定）・`copy-core.sh`（コアのコピーとテスト）・`check-no-feedback-in-prod.sh`（本番の成果物の検査）・`check-android-release.sh` / `check-ios-release.sh`（release の APK・`.app` の権限と設定も見る）・`watch-inbox.mjs`（Inbox を見張り、新しい記録ごとに知らせる・コマンドを実行する）・`single-html.mjs`（1 枚の HTML を作る・データを読み書きする。e2e も同じ場所）・`review.mjs`（Review の cli）・`decisions.py`（判断の記録） |

## 環境ごとの対応表

| 機能 | DOM | React + Vite | Astro | Electron | Tauri | 1 枚の HTML | Android（Compose） | CMP（Android・iOS・Desktop・Web） | iOS（SwiftUI） |
|---|---|---|---|---|---|---|---|---|---|
| 必須の流れ（入る → 選ぶ → 送る → 記録ができる。あわせて、下の画面にクリックが届かないことと本番の検査） | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 入口 | ホットキー・既存の dev panel から `enter()` | 同左 | Dev Toolbar のアプリ | 開発メニューの項目 | ホットキー | 右下のボタン | 画面の隅の「FB」ボタン | 同左 | 同左 |
| 送り方（Transport） | HTTP | HTTP | toolbar のメッセージ | IPC | HTTP | クリップボード | HTTP | HTTP | HTTP |
| O1 スクリーンショット | ✅ html2canvas | ✅ html2canvas | 📝 modern-screenshot | ✅ `capturePage` | — | — | ✅ graphics layer | ✅ graphics layer | ✅ `drawHierarchy` |
| O2 下書き | 🧩 | 🧩 | 📝 | 🧩 | 🧩 | ✅ | — | — | — |
| O3 複数選択 | — | — | 📝 | — | — | ✅ | — | — | — |
| O4 テキストの選択 | — | — | 📝 | — | — | ✅ | — | — | — |
| O5 ページ全体 | — | — | 🧩 | — | — | ✅ | 🧩 | 🧩 | — |
| O6 場所の手がかり | ✅ CSS セレクタ | ✅ CSS セレクタ | ✅ XPath・セレクタ | ✅ CSS セレクタ | ✅ CSS セレクタ | ✅ JSON の場所 | — | — | — |
| O7 popover | — | — | ✅ | — | — | ✅ | — | — | — |
| O8 スマホ幅 | — | — | ✅ | — | — | ✅ | — | — | — |
| O9 テーマ追従 | — | — | ✅ | — | — | 🧩 | — | — | — |
| O10 メモ | — | — | 📝 | — | — | — | — | — | — |
| O11 オプションの記憶 | 🧩 | 🧩 | — | 🧩 | 🧩 | — | — | — | — |

✅ ひな形にコードがあり、その環境で動かして確かめた　🧩 ひな形にコードはあるが、その機能はその環境で動かしていない　📝 作り方だけ（コードは無い。実際の運用で使った作り方）　— 無い

CMP の Desktop は、ウィンドウを人が操作するところまでは確かめていない（同じ画面を UI テストで動かして送った）。モバイルの実機（USB の Android・iOS）も未確認。

機能の中身は [`references/concepts/ux-to-ai.md`](./feedback-mode/references/concepts/ux-to-ai.md)、各環境でどのバージョンをどう確かめたかは各 platform・フレームワークのファイルの冒頭。

## 成熟度と既知の制約

status は **Experimental**。テストで確かめたもの:

- コア: メモリ・ファイル・HTTP の Sink に対する `node:test` 36 件 + skip 1 件
- TypeScript 版のコア: vitest 32 件
- `review.mjs`: `node:test` 19 件、`decisions.py`: unittest 21 件、`watch-inbox.mjs`: `node:test` 8 件

adapter は、ひな形をそのままコピーした最小アプリを実際に動かして確かめた。

- DOM と React 19 + Vite 7（ヘッドレスの Chromium。html2canvas のスクショも）
- Astro 7（Starlight の実サイトと最小プロジェクト）
- Electron 38（xvfb + Playwright の `_electron`）、Tauri 2（Linux の xvfb + tauri-driver）
- Android の Compose（エミュレータ API 36.1）
- Compose Multiplatform（Android エミュレータ・iOS シミュレータ・wasmJs の Chrome。Desktop は UI テストで 1 件送るまで）
- iOS の SwiftUI（iOS 26.2 シミュレータ）

USB の Android 実機と iOS 実機はまだ確かめていない。上の環境はどれも、本番の成果物を `check-no-feedback-in-prod.sh` で検査した。
実際に動かしたものだけを載せている。どのバージョンで何を確かめたかは、各 platform・フレームワークのファイルの冒頭に書いた。リリース前には必ず成果物を検査すること。
