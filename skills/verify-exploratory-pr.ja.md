# verify-exploratory-pr

[English](./verify-exploratory-pr.md)

Kotlin プロジェクト (Android / JVM / KMP / Compose / server-side Kotlin) の PR を、
複数の subagent で並列に、探索的に検証するための運用規約。

## インストール

```sh
gh skill install tbsten/skills verify-exploratory-pr
```

## 概要

OSS の PR を、メンテナと並走しながら多角的に深く audit するワークフローを、skill として
まとめたもの。主管 (orchestrator) は検証の各回 (iter) を始める前に SKILL.md を読み直し、
関連する節を各 subagent の prompt に入れる。5 つの category (cat) の subagent がすべて終わったら、
SKILL.md §17 の終了条件を機械的に確かめる。

## 使うべきタイミング

以下のような状況でこの skill を呼ぶ:

- 規模のある PR を複数 iter (典型: 5〜20 iter) にわたって深く audit したい
- **N 個の subagent** (デフォルト 5) を category ごとに並列で起動し、検証する領域を分担させたい
- PR スレッドを荒らさず、番号付き ticket pool で発見を管理したい
- どのタイミングで **PR コメントを投稿**し、どれを ticket だけに留めるか判断したい
- メンテナの反応の速さ (latency) に合わせて、loop を回す間隔を調整したい
- 期限が来たらきれいに終わらせたい (振り返りと cluster 分析を含む)

PR 差分ではなく **main** を 60 分 single-shot で見るだけなら、兄弟 skill
[`verify-exploratory-nightly`](./verify-exploratory-nightly.ja.md) を使う。

## 5 つの category

| cat | 担当領域 | build 必要 |
|-----|---------|-----------|
| cat1 | ソースコード静的解析 | ✗ |
| cat2 | PR / 環境 / docs / CI | ✗ |
| cat3 | build / test (動的、隔離 cache) | ✓ |
| cat4 | e2e / happy path (MCP 駆動) | ✓ |
| cat5 | 同分野ライブラリ比較 / ほかの cat が扱わない観点 | ✗ または ✓ |

各 cat の観点 (angle) の詳細は
[`category-roles.md`](./verify-exploratory-pr/references/category-roles.md) にある。
同じファイルに、Kotlin プロジェクトのジャンルごとの比較対象ライブラリも載せている。ジャンルは
Compose / KMP utility / DI / annotation-processor / compiler plugin / server framework / test library / build tooling。

## 最優先の制約 (ほかのすべてのセクションより優先)

次の 2 つは、skill のほかのどの指示よりも優先する。

- **A. ループを止めない** — 1 回の検証が終わったら、SKILL.md §17 の終了条件を順に確かめる。
  満たしていなければ、すぐ次の回を始める。次に何をするかをユーザーに聞き返さない
- **B. ユーザーの指摘はその場で skill に反映する** — 新しい運用ルールを 1 回でも指摘されたら、
  同じターンのうちに skill のファイルへ書き込む。その場限りのプロンプト調整やセッションのメモで済ませない

## 一時ディレクトリ規約

すべての一時ファイル / log / sandbox / ticket は以下に配置:

```
.local/tmp/exploratory-pr-<id>/
├── FINAL-SUMMARY.md
├── problems/<NNNN>-<slug>.md
├── log/iter<N>-cat<X>-*.log
├── gradle-isolation/cat<N>/
├── iter<N>-poc/           # PR コメント投稿前 PoC sandbox
└── iter<N>-cat<X>/sandbox/ # cat 専用 source 改変 sandbox
```

`<id>` は通常 PR 番号、stacked PR を audit する場合は `186-187` のような range。

## 同梱スクリプト & テンプレート

loop のうち毎回同じ手順で済む処理は script として同梱しており (`bash` / `git` / `jq` / `gh`)、
orchestrator と各 cat は script をそのまま実行する:

| Script / template | 役割 |
|-------------------|------|
| `scripts/init-exploration.sh <pr-id>` | 探索ディレクトリの scaffold + FINAL-SUMMARY.md 雛形 (cluster family 表込み) |
| `scripts/new-ticket.sh --cat N --severity P0..P3 --slug <slug> --id <pr-id>` | 5 並列 cat 横断のアトミック採番 (予約 range・renumber 不要) + ticket 雛形生成 |
| `scripts/pr-state.sh <pr>` | force-push の検出 / 新規 commit / メンテナの反応時間の帯 / 自分のコメント数としきい値 (8 件超で警告、12 件超で停止) / 未 resolve の thread 数を、1 つの JSON で出力する |
| `templates/kick-prompts/cat1.md 〜 cat5.md` | 各 cat の subagent kick プロンプト雛形 — orchestrator は `<id>` と `<iter>` を差し込むだけ |

## 参照ドキュメント

詳細な運用規約は以下に分割:

- [`category-roles.md`](./verify-exploratory-pr/references/category-roles.md) — 各 cat の
  担当領域 / angle / MCP driver 対応表、ジャンル別の比較対象ライブラリ一覧
- [`pdca-workflow.md`](./verify-exploratory-pr/references/pdca-workflow.md) — 動的検証の
  5 段階 PDCA cycle、改変して試せる設定ファイルの範囲、出力の確かめ方
- [`ticket-format.md`](./verify-exploratory-pr/references/ticket-format.md) — 採番契約
  (script が採番)、ディレクトリ構成、ファイル format、重要度 / 重複回避ルール
- [`pr-comment-policy.md`](./verify-exploratory-pr/references/pr-comment-policy.md) —
  投稿閾値、cluster policy、飽和上限、投稿前必須 PoC、自己訂正コメント format、
  メンテナの反応時間に合わせた投稿間隔
- [`cluster-families.md`](./verify-exploratory-pr/references/cluster-families.md) — C-1 〜
  C-11 family 分類 (follow-up PR scope 設計用)
- [`retrospective-meta.md`](./verify-exploratory-pr/references/retrospective-meta.md) —
  過去 phase の指摘 table、lag pattern 解釈、table のメンテナンス方法

## 前提条件

- Git 管理された Kotlin / Gradle プロジェクト
- `gh` CLI 認証済み。同梱 script 用に `jq` も必要
- `.local/` が `.gitignore` 済み
- 検証対象の種類に対応する MCP driver (web = Playwright、Android = Maestro、
  IDE plugin = IntelliJ-MCP など) — cat4 でのみ必要
- 主管が N 並列 subagent と background task を起動できる環境
