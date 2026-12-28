---
name: feedback-mode
description: >-
  アプリの debug ビルドに「フィードバックモード」（画面の部品を選んでコメントすると、画面・状態・ログ・スクリーンショット付きの記録が
  置き場に溜まる）を入れ（setup）、溜まった記録を Claude Code が実装・調査・設計に振り分けて消化する（loop）skill。
  Web（DOM・React・Astro）・Desktop（Electron・Tauri）・モバイル（Android の Compose・Compose Multiplatform・iOS の SwiftUI）を adapter で差し替え、
  保存方法（置き場・添付・git に入れるか・記録の形）は setup で人が選ぶ。本番ビルドには入れない。
  agent の指摘を画面の印と popup で人に答えてもらう Review、人の判断を溜めて二度聞かない判断の記録、
  agent が作る 1 枚の HTML に人がコメントして返す仕組みも扱う。
  Use when requested: "フィードバックモードを作って", "アプリにフィードバック機能を入れたい", "debug ビルドにフィードバックを入れたい",
  "フィードバックの保存先を変えたい", "feedback を対応して", "溜まったフィードバックを処理", "feedback ループを回したい",
  "フィードバックが来たらすぐ対応して", "feedback を見張って",
  "指摘を画面で見せたい", "直さないと答えたのをまた聞かないで", "レポートの HTML にコメントできるようにしたい",
  "add feedback mode to my app", "process the feedback inbox", "show review findings to a human".
metadata:
  status: Experimental
  group: テスト・検証
  dev-kotlin-android-app: recommended
---

# feedback-mode

アプリの debug ビルドに「フィードバックモード」を入れ（**setup**）、溜まった記録を消化する（**loop**）。逆向きの **Review**（agent の指摘に人が答える）も扱う。

```
人 ──（アプリの上で部品を選んでコメント）──▶ adapter ──Transport──▶ 受け口 ──▶ Sink（Inbox）
                                          環境ごとに差し替え            共通（core）     ファイル / HTTP
Inbox ──▶ loop（オーケストレータが分類 → サブエージェントが対応 → archive → 報告）
agent ──（指摘）──▶ review/ ──▶ 人がボタンで答える ──▶ loop が拾う・判断の記録に写す
```

**呼ばれたら、まず §1 でタイミングを決め、その行のファイルだけを読む**。全部を最初から読まない。パスはこの SKILL.md のあるディレクトリ（`${CLAUDE_SKILL_DIR}`）基準。具体的なパス（`feedback/` など）は例なので、導入先の値に読み替える。

## 1. タイミングを決める

1. 人の明示が最優先: 「作って・入れたい・導入」→ **setup**、「対応して・ループ・処理して・見張って」→ **loop**（見張りは `references/workflows/loop/watch.md`）、両方 → setup のあと loop。「指摘を見せたい・人に答えてもらいたい」→ **review**、「判断を記録して」→ `references/workflows/review/decisions.md`、「agent が作る HTML にコメントできるように」→ `references/frameworks/single-html.md` だけ。「保存先を変えたい」→ `references/concepts/policies.md` §4 と `references/catalog.md` §3 だけ。
2. 明示が無ければ判定 script を実行する（読み取りだけ。末尾に `VERDICT=` を出す）。script は読解・書き換え・再実装せず、そのまま実行する。

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/detect.sh" <対象リポジトリのルート>
```

| VERDICT | 状況 | 読むもの |
|---|---|---|
| `setup` | 置き場も配線も無い | `references/workflows/setup.md` と、そこで選ぶ platform・フレームワークのファイル 1 枚ずつ |
| `partial` | 配線はあるが記録が無い | `references/workflows/setup.md` の手順 8〜10 だけ → 記録が 1 件できたら loop |
| `loop` | 置き場がある（配線の有無は問わない） | `references/workflows/loop/loop.md` |
| `review` | `review/` だけがある | `references/workflows/review/review.md` |

- 判断がつかない（結果が食い違う・候補が複数・Sink が不明）ときは、人に 1 つだけ聞く。推測で書き込みや移動をしない。
- 対象環境に独自の消化用 skill（`feedback-loop` など）があれば、loop はそれを正とし、`references/workflows/loop/` は差分の確認に使う。
- 出力に `NOTE: review/` が出たら、loop のついでに `references/workflows/review/review.md` §8 で人の答えを処理する。
- 途中で別のタイミングが必要になったときだけ、その入口を読む（loop 中に受け口を直したい → setup、など）。

## 2. references の並び

references と assets/templates は**共有したい内容のレイヤー**で分かれている。1 枚に違うレイヤーを混ぜない。

| レイヤー | 置き場 | 中身 | 読み方 |
|---|---|---|---|
| 抽象 | `concepts/` | どの環境でも同じ考え方: 構成と通信・人 → agent / agent → 人の体験・記録の形・方針・差し込み口 | 手順の中で指されたところだけ |
| 中間（プラットフォーム） | `platforms/` | フレームワークに依らない構成: 受け口への届かせ方・debug だけに入れる仕組み・成果物の検査・既存の基盤 | 選んだ 1 枚だけ（受け口が別プロセスなら `receiver-node.md` も） |
| 具体（フレームワーク） | `frameworks/` | 差し込み口の埋め方・ひな形の置き方・そのフレームワークの注意 | 選んだ 1 枚だけ |
| 道標 | `catalog.md` | どの環境でどの platform・フレームワークのファイルとひな形を使うか | 環境を選ぶとき |
| 手順 | `workflows/` | タイミングごとの手順（setup・loop・review）。上の層を指す | §1 で決めたもの |

```
references/
├ catalog.md        環境ごとに読むもの・optional のひな形・受け口と設定の渡し方・本番の検査
├ concepts/         architecture（部品と通信・Sink の契約・受け口の API）・ux-to-ai（人 → agent の振る舞い）・ux-to-human（agent → 人の Review）・data（記録の形）・policies（debug 限定・既存の基盤・ログ・保存方法）・adapter（差し込み口・作り方・DOM が無い UI）
├ platforms/        receiver-node（受け口側）・browser（＋ browser/: interaction・locate・memo）・android・ios
├ frameworks/       dom・react・astro・single-html・electron・tauri・compose・cmp・swiftui
└ workflows/        setup.md・loop/（loop・subagent-prompt・full-check・lessons・watch）・review/（review・decisions）
```

## 3. 同梱のテンプレートと script

| パス | 中身 |
|---|---|
| `assets/templates/concepts/` | `data/`（送信 body と記録の frontmatter の JSON Schema・記録とメモの例）・`review/`（Review の指摘・人が足す選択肢・判断の記録の例） |
| `assets/templates/platforms/receiver-node/` | 受け口側のコア（JS）: Sink の契約と `submitFeedback`・採番・redact・記録の組み立て（`feedback-core.mjs`）、Sink（ファイル・メモリ・HTTP）、HTTP の受け口（`feedback-dev-server.mjs`）、`node:test`（36 件 + 1 skip） |
| `assets/templates/platforms/receiver-node-ts/` | コアの TypeScript 版（ファイル・メモリの Sink・採番・パス検査）と vitest の契約テスト（32 件） |
| `assets/templates/platforms/android/`・`ios/` | debug だけに入れる設定（Android の debug の manifest と cleartext の設定・iOS の Debug の xcconfig と Info.plist の断片） |
| `assets/templates/frameworks/dom/` | DOM 版のフィードバックモード（`feedback-mode.js`）・開発ビルドの入口・暫定のログ |
| `assets/templates/frameworks/astro/` | Astro の Dev Toolbar 統合（受け口）と toolbar アプリ・dist の検査 |
| `assets/templates/frameworks/single-html/` | agent が作って人に渡す 1 枚の HTML のひな形（JSON から描く殻 + コメント + 質問への回答）・例のデータ |
| `assets/templates/frameworks/electron/` | main の IPC の受け口・開発時だけの preload・renderer の入口・既存の開発用メニューに足す例 |
| `assets/templates/frameworks/compose/`・`cmp/`・`swiftui/` | Compose（Android・CMP 共通の `FeedbackRoot` / `Modifier.fbTarget`、Android の debug / release の `FeedbackHost`）・CMP（ターゲットごとの差し込み）・SwiftUI（`.fbTarget`・オーバーレイ・スクショ） |
| `scripts/detect.sh` | タイミングの判定（読み取りだけ） |
| `scripts/copy-core.sh` | 受け口側のコアを導入先の `core/` にコピーして `node --test` を通す |
| `scripts/check-android-release.sh`・`check-ios-release.sh` | release の APK・`.app` にフィードバックのコード・URL・権限・設定が残っていないかを見る |
| `scripts/check-no-feedback-in-prod.sh` | 本番の成果物にフィードバックモードの痕跡が無いかを grep |
| `scripts/single-html.mjs` | 1 枚の HTML を作る・データ（JSON）を取り出す・差し替える・検査する（`node:test` 5 件）。殻を直したら `single-html.e2e.cjs`（ヘッドレスの Chromium）、Android の Chrome は `single-html.android-chrome.cjs` |
| `scripts/watch-inbox.mjs` | Inbox（ファイル・`--url` で HTTP の受け口）を見張り、新しい記録ごとに `NEW <id> <ref>` を出す。`--once`・`--exec`・`--timeout`（`references/workflows/loop/watch.md`。`node:test` 8 件） |
| `scripts/review.mjs` | Review の cli（`node:test` 19 件） |
| `scripts/decisions.py` | 判断の記録の検査・照合・Review からの写し（unittest 21 件） |

## 4. 共通の注意

- 導入先のコードを書き換える、記録を archive する、外部（tracker・サーバ）へ送る前には、方針を人に示して承認を取る。archive はオーケストレータだけが行う。
- script（`scripts/*.sh`・`scripts/review.mjs`・`scripts/decisions.py`）は読解・書き換え・再実装せず、そのまま実行する。失敗したら stderr の指示に従い、原因を分析して人に報告する。
- 各 platform・フレームワークの検証状況は、そのファイルの冒頭と `references/catalog.md` §1。未検証の組み合わせを使うときは、そう人に伝え、本番の成果物の検査を必ず通す。
