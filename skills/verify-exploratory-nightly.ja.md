# verify-exploratory-nightly

[English](./verify-exploratory-nightly.md)

Kotlin プロジェクトの `main` ブランチを、nightly CI の中で 60 分 1 回だけ探索的に検証する skill。
見つけた問題を 1 件ずつ Markdown の issue ファイルに書き出し、最後に SUMMARY.md を作る。PR やリポジトリには何も書き込まない (read-only)。

## インストール

```sh
gh skill install tbsten/skills verify-exploratory-nightly
```

## 使い方

`anthropics/claude-code-action` を cron schedule で回すなど、nightly CI job から次のように頼む。

```
main ブランチを nightly の探索的検証にかけて
```

<details><summary>兄弟 skill の verify-exploratory-pr との違い</summary>

| | [`verify-exploratory-pr`](./verify-exploratory-pr.ja.md) | verify-exploratory-nightly |
|--|----------------------------|---------------------------------|
| 対象 | 特定 PR の diff | 最新 `main` |
| 使える時間 | 期限まで繰り返す | 60 分で 1 回だけ |
| 並列度 | 5 並列 subagent | 1 agent、cat1 → cat5 を順に |
| 出力 | PR コメント + ticket | issue Markdown ファイルのみ |
| 副作用 | PR コメント投稿 | なし (read-only) |

</details>

## 何が起きるか

次の 5 つのカテゴリを順に調べる。詳細は [`references/categories.md`](./verify-exploratory-nightly/references/categories.md) にある。

- **cat1 静的解析** — KDoc・Single source of truth・silent failure・型設計・TODO
- **cat2 CI ログと docs の整合** — nightly の warning、公開 API の baseline のずれ、README / docs / CHANGELOG の整合
- **cat3 ビルドとテスト** — プロジェクトの主要な `test` task を実際に回す
- **cat4 上流のリリース** — Kotlin / Compose Multiplatform / Gradle / AGP の最新版と `libs.versions.toml` を比べる
- **cat5 そのほかの観点** — 同分野ライブラリとの比較、sample-app の起動、semver の確認など

見つけた問題は、その場で `.local/tmp/exploratory-nightly-<date>/issues/<NN>-<slug>.md` に書き出す。
job がタイムアウトしても、それまでの発見は残る。
開始から 50 分で新しい探索をやめ、残り 10 分で重複をまとめて SUMMARY.md を作る。
issue ファイルの形式は [`references/issue-format.md`](./verify-exploratory-nightly/references/issue-format.md) で決めている。

Slack / Discord / GitHub Issue への通知はこの skill の範囲外である。
通知したいときは、後続の CI step で `issues/` のファイルを `sort` 順に読んで送る。

## 前提条件と制約

- Git 管理された Kotlin / Gradle プロジェクト (Android / JVM / KMP / Compose / server-side)
- CI 環境で `gh` CLI・`jq`・`curl` が使える
- `.local/` が `.gitignore` 済み
- skill を起動する CI workflow ファイル (例: `.github/workflows/nightly-checking.yml`) が schedule で動く
- PR コメント・Issue 起票・push・ブランチ操作はしない。結果はファイルとしてだけ残る
