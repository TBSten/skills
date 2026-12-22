# feedback-mode

[English](./feedback-mode.md)

アプリに **debug ビルド限定のフィードバックモード** を組み込み、溜まったフィードバックを Claude Code に消化させる。
動いているアプリの上で部品を選んでコメントすると、画面・状態・ログ・スクリーンショット付きの記録が置き場に溜まる。

[![デモ: Astro の docs サイトで見出しを選んでコメントを送る](./feedback-mode-demo.gif)](./feedback-mode-demo.mp4)

Astro の docs サイトで、見出しを選んでコメントを書いて送るまで（約 50 秒。[動画（mp4）](./feedback-mode-demo.mp4)）。

## インストール

```sh
gh skill install tbsten/skills feedback-mode
```

## 使い方

Claude Code に次のように頼む。スキルは頼まれた内容と、置き場・配線の有無から、何をするかを決める。

| 頼み方の例 | 起きること |
|---|---|
| 「アプリにフィードバック機能を入れたい」 | **setup**: 環境に合わせて入口・部品の選択・送り方を組み込む。保存方法（置き場・添付・git に入れるか・記録の形）はその場で人が選ぶ |
| 「溜まったフィードバックを処理」「feedback を見張って」 | **loop**: 記録を実装・調査・設計に振り分けてサブエージェントに任せ、対応済みを archive して報告する |
| 「フィードバックの保存先を変えたい」 | 保存先（ローカルのファイル・開発機への HTTP 受け口・Issue トラッカー・クラウドストレージ）を差し替える |
| 「指摘を画面で見せたい」 | **Review**: agent の指摘を画面の該当箇所の印と popup で見せ、人にボタンで答えてもらう |
| 「直さないと答えたのをまた聞かないで」 | **判断の記録**: 人の答えを git に溜め、次の回はそれと照らし合わせてから指摘を出す |
| 「レポートの HTML にコメントできるようにしたい」 | agent が作る 1 枚の HTML に、人が項目を選んでコメントし、チャットに貼って返せるようにする |

## 何が起きるか

### フィードバックを集めて消化する

1. 人がアプリでフィードバックモードに入り、部品を選んでコメントを書く
2. アプリが文脈（どの部品か・画面の状態・直近のログ・選んだ部品を枠で囲んだスクリーンショット）を付け、**1 件 = 1 記録**として置き場（Inbox）に保存する
3. Claude Code が置き場を読み、記録を振り分けてサブエージェントに任せ、対応済みの記録を archive して報告する

すでに debug menu・開発者向け画面があれば、新しい入口は作らず、そこに 1 項目足す。

### agent から人へ返す

人から agent への向きだけでなく、agent から人への向きの道具もある。

| 道具 | 中身 |
|---|---|
| **Review** | agent がレビュー・チェックで見つけた指摘を `<Inbox>/review/*.md` に書く。人は画面上の印と popup（またはチャット）で読み、「解決済みにする / 直さない / 直してもらう / 人が足した選択肢」で答える。cli は [`scripts/review.mjs`](./feedback-mode/scripts/review.mjs) |
| **判断の記録** | 「直さない・このまま・後で・方針」を git の `.claude/feedback-decisions/` に溜め、同じことを二度聞かない。[`scripts/decisions.py`](./feedback-mode/scripts/decisions.py) |
| **静的な HTML のフィードバック** | agent が作る 1 枚のレポート・チェックリストに、人が項目を選んでコメントする。コメントは回答とまとめてコピーし、チャットに貼る |

## 対応環境

| 環境 | 入口 | 送り方 | スクリーンショット |
|---|---|---|---|
| DOM | ホットキー・既存の dev panel から `enter()` | HTTP | ✅ html2canvas |
| React + Vite | 同左 | HTTP | ✅ html2canvas |
| Astro | Dev Toolbar のアプリ | toolbar のメッセージ | 📝 modern-screenshot |
| Electron | 開発メニューの項目 | IPC | ✅ `capturePage` |
| Tauri | ホットキー | HTTP | — |
| 1 枚の HTML | 右下のボタン | クリップボード | — |
| Android（Compose） | 画面の隅の「FB」ボタン | HTTP | ✅ graphics layer |
| CMP（Android・iOS・Desktop・Web） | 同左 | HTTP | ✅ graphics layer |
| iOS（SwiftUI） | 同左 | HTTP | ✅ `drawHierarchy` |

✅ ひな形にコードがあり、その環境で動かして確かめた　🧩 ひな形にコードはあるが、その機能はその環境で動かしていない　📝 作り方だけ（コードは無い）　— 無い

どの環境も、必須の流れ（入る → 選ぶ → 送る → 記録ができる。あわせて、下の画面にクリックが届かないことと本番の検査）を動かして確かめた。
各環境でどのバージョンをどう確かめたかは、各 platform・フレームワークのファイルの冒頭に書いた。

<details><summary>オプション機能の対応表</summary>

| 機能 | DOM | React + Vite | Astro | Electron | Tauri | 1 枚の HTML | Android（Compose） | CMP | iOS（SwiftUI） |
|---|---|---|---|---|---|---|---|---|---|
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

機能の中身は [`references/concepts/ux-to-ai.md`](./feedback-mode/references/concepts/ux-to-ai.md) にある。

</details>

環境ごとに読むファイルの対応表は [`references/catalog.md`](./feedback-mode/references/catalog.md)、全体像は [`SKILL.md`](./feedback-mode/SKILL.md) にある。

## 前提・制約

- status は **Experimental**
- 本番ビルドには入れない。配線はビルド時に消し（DCE + 動的 import、`#if DEBUG`、debug source set、別 entrypoint など）、実行時の `enabled` は保険にする。リリース前には必ず [`scripts/check-no-feedback-in-prod.sh`](./feedback-mode/scripts/check-no-feedback-in-prod.sh) で本番の成果物を検査すること
- ログ基盤は作らない。`getRecentLogs` の差し込み口からログを読んで添付するだけである
- 同梱の Sink はローカルのファイル・メモリ（テスト用）・HTTP。Issue トラッカー・クラウドストレージは概要のみ
- USB の Android 実機と iOS 実機は確かめていない。CMP の Desktop は、ウィンドウを人が操作するところまでは確かめていない（同じ画面を UI テストで動かして送った）
