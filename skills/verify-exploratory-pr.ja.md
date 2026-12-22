# verify-exploratory-pr

[English](./verify-exploratory-pr.md)

Kotlin プロジェクト (Android / JVM / KMP / Compose / server-side Kotlin) の PR を、複数の subagent で並列に、探索的に検証するスキル。
OSS の PR をメンテナと並走しながら深く確かめ、PR スレッドを荒らさずに発見を管理する。

## インストール

```sh
gh skill install tbsten/skills verify-exploratory-pr
```

## 使い方

検証したい PR を指定して頼む。

```
PR #186 を探索検証して
stacked PR の #186 と #187 を多角的に audit して
```

規模のある PR を、何回かの検証 (典型的には 5〜20 回) にわたって深く確かめたいときに向く。
PR 差分ではなく **main** を 60 分で一度だけ見るなら、兄弟 skill [`verify-exploratory-nightly`](./verify-exploratory-nightly.ja.md) を使う。

## 何が起きるか

1 回の検証で、次の 5 つの観点 (category) の subagent を並列に動かす (既定 5 並列)。

| category | 担当領域 | build 必要 |
|-----|---------|-----------|
| cat1 | ソースコード静的解析 | ✗ |
| cat2 | PR / 環境 / docs / CI | ✗ |
| cat3 | build / test (動的、隔離 cache) | ✓ |
| cat4 | e2e / happy path (MCP 駆動) | ✓ |
| cat5 | 同分野ライブラリ比較 / ほかの cat が扱わない観点 | ✗ または ✓ |

- 見つけたことは、番号付きの ticket として `.local/tmp/exploratory-pr-<id>/problems/` に溜める
- PR コメントにするのは、投稿前に PoC で確かめたものだけにする。自分のコメントが多すぎると警告し、さらに増えると投稿を止める
- 期限が来たら、振り返りと発見の分類 (cluster 分析) を `FINAL-SUMMARY.md` にまとめて終える

各 category の観点や投稿の基準などの運用規約は [`SKILL.md`](./verify-exploratory-pr/SKILL.md) と [`references/`](./verify-exploratory-pr/references/) にある。

## 注意点

- 1 回の検証が終わっても、終了条件を満たすまで次の回を自動で始める。次に何をするかをユーザーに聞き返さない
- 運用ルールを 1 回でも指摘されると、その場で skill のファイルに書き込む

## 前提条件

- Git 管理された Kotlin / Gradle プロジェクト
- `gh` CLI 認証済み。同梱 script 用に `jq` も必要
- `.local/` が `.gitignore` 済み
- 検証対象の種類に対応する MCP driver (web = Playwright、Android = Maestro、
  IDE plugin = IntelliJ-MCP など) — cat4 でのみ必要
- 主管が N 並列 subagent と background task を起動できる環境
