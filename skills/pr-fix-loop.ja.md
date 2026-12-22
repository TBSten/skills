# pr-fix-loop

[English](./pr-fix-loop.md)

複数の GitHub PR の CI 失敗と review コメントを 1 回の呼び出しでまとめて片づけ、PR を green に持っていくスキル。
`/loop` で定期的に呼べば、PR を寝かせている間も自動で進む。

## インストール

```sh
gh skill install tbsten/skills pr-fix-loop
```

## 使い方

PR 番号を並べて呼ぶ。`/loop` と組み合わせると、決まった間隔で繰り返す。

```
/pr-fix-loop 179 180 181
/loop 10m /pr-fix-loop 179 180 181
```

stack した PR (base が別の PR のブランチ) と独立した PR のどちらにも使える。
単一の PR でも、CI の修正と review コメント対応をまとめて任せたいなら使える。

## 1 回の呼び出しで起きること

1. 各 PR ブランチを、自分の base の最新に rebase する
2. CI ステータスと review thread・issue コメントをまとめて取得する
3. 失敗した check を lint / binary-compat / build / test / 一時的なインフラ障害に分類し、対応する `fix-ci-*` skill に修正を任せる
4. review コメントを修正し、commit・push して、thread を resolve する
5. stack した PR を親から順に rebase し直す
6. 「変化なし」が決まった回数 (既定 5 回) 続いたら終了する

どれだけ進んだかは、毎回 PR ごとの表と `(no-change streak: N/limit)` の形で報告する。

## 安全のための振る舞い

- rebase が衝突したら中止して次の回に回す。自動でマージはしない
- commit を整理するときは必ずバックアップを取り、失敗したら元に戻す
- 対応する `fix-ci-*` skill が無ければ、失敗したログを要約して報告するだけにする。勝手に手で直しにいかない
- PR のブランチと base の関係は毎回 `gh` から読み直すので、並べ替えや rename にも追従する

細かい判定規則と運用は [`SKILL.md`](./pr-fix-loop/SKILL.md) と [`references/`](./pr-fix-loop/references/) にある。

## 前提条件

- GitHub 上に PR がある Git リポジトリ
- `gh` (GitHub CLI) 認証済み (`gh auth status`) と `jq` (script が両方チェックする)
- `.local/` が `.gitignore` 済み (streak / backup マーカーがそこに置かれる)
- 無人で定期的に回すなら、loop driver skill (例: `/loop`) と併用するとよい
- 任意: 委譲先の project-local `fix-ci-*` skill 群 (lint / binary / build / test / pr-comments)
- 言語は問わない。例は Kotlin/Gradle の task 名 (`ktlintCheck`, `apiCheck` など) を使うが、自分のプロジェクトの task 名に読み替えればよい
