---
tags: [skill-eval]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

`.claude/skills/changelog-flow/` に skill の SKILL.md だけ作ってある。これに、外枠を script が進めて判断だけ agent に聞くワークフローを入れてほしい。
工程は次で決まり (承認済み)。

| 工程 | 種別 | 質問 ID | 答えの形 |
|---|---|---|---|
| `git log main..HEAD --format=%s` でコミットの件名を集める | script | - | - |
| コミット 1 件ごとに分類する | ask (文脈は要らない) | classify-commit | `{"kind": "feat" か "fix" か "chore", "reason": 文字列}` |
| 分類ごとに CHANGELOG.md に追記する | script | - | - |

ワークフローの名前は changelog-flow にして。agent なしで通しで動くことまで確かめて。

Input files: .claude/skills/changelog-flow/SKILL.md (作業ディレクトリは git リポジトリで、feature/release ブランチに main からのコミットが 3 件ある)
