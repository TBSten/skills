---
name: workflow-skill-creator
description: >
  大きなワークフローを持つ Agent Skill を、「外枠は CLI (script) が決定的に進め、判断が要る工程だけ CLI から
  agent に質問する」形で作る。skill 作成の基本は anthropics/skills の skill-creator に任せ、その上に
  工程の分け方、ask-command の契約 ({CLAUDE_DEFAULT} などのプリセット、呼び出し元セッションの fork)、
  答えの検証・聞き直し・ログ、雛形とテスト用 fixture を足す。
  Use when requested: "ワークフローの skill を作りたい", "決定的な処理を script にした skill",
  "CLI から agent に質問したい", "script の途中で LLM に判断させたい", "ask-command", "外枠を CLI で制御したい",
  "agent が再実行してくれない", "workflow skill creator".
metadata:
  status: Experimental
  group: Agent / Skill 開発
---

# workflow-skill-creator

ワークフローの外枠を CLI が握り、判断が要る工程だけ agent に聞く skill を作る。
skill そのものの作り方 (SKILL.md・description・評価と改善の回し方) は skill-creator に従い、この skill はその上に載せる設計と道具だけを扱う。

## 検証状況

Claude Code 2.1.334・bash・jq 1.7 (Linux) で次を実際に動かして確かめた。

- `scripts/maintain/test-ask-agent.sh` (偽の claude と偽の ask-command で 17 件)
- `scaffold.sh` → `check-workflow-skill.sh --smoke` の通し実行
- 本物の `claude` で `{CLAUDE_NO_CONTEXT}`・`{CLAUDE_DEFAULT}` (fork して呼び出し元の会話を踏まえて答える)・独自コマンド (`claude -p --model haiku ...`)
- `{PARENT}` で Stop hook が終了を止め、agent が答えを書いてワークフローが進むこと (hook は `claude -p --settings` で登録)
- `{HUMAN}` (疑似端末から入力)

Codex など Claude Code 以外の agent での独自コマンドは確かめていない。

## 前提

- skill-creator を使える状態にする。skill として入っていればそれを使い、無ければ https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md を読んで従う
- bash と jq がある。`{CLAUDE_DEFAULT}` で呼び出し元セッションを fork するには Claude Code v2.1.132 以降が要る

## 手順

### Step 1: 工程を分ける

`references/design/design-guide.md` を読み、ユーザと一緒にワークフローを工程表にする。各工程について次を決め、表にしてユーザの承認を得る。

- 種別: script で決定的に処理するか、agent に聞くか
- 聞く工程なら: 質問の ID、答えの JSON schema、呼び出し元の文脈が要るか (要らなければ `--no-context`)

### Step 2: skill の土台を skill-creator で作る

skill-creator の手順で SKILL.md (name・description・概要) を作る。工程の中身は SKILL.md に書かない。Step 3 で足す script が工程の正本になる。

### Step 3: ワークフロー CLI を足す

script を読解・書き換え・再実装せず、そのまま実行する。

```bash
${CLAUDE_SKILL_DIR}/scripts/build/scaffold.sh --dest <skill-dir> --name <workflow-name>
```

`scripts/<workflow-name>.sh`・`scripts/lib/ask-agent.sh`・Stop hook・schema の例が置かれ、SKILL.md の末尾に「実行」の節が足される。
`OK scaffold` が出れば成功。

### Step 4: 工程を実装する

`scripts/<workflow-name>.sh` の工程関数を、Step 1 の工程表どおりに書き換える。

- agent への質問は必ず `ask_agent ID SCHEMA < 質問本文` で行う。`claude -p` などを直接呼ばない
- 質問本文はヒアドキュメントで stdin に渡す。大きな資料は本文に貼らず、ファイルに書いてパスを示す
- 答えは `jq` で取り出す。`ask_agent` が失敗したら `exit 4` で止める
- schema は `scripts/schemas/` に置く。`required` と `enum` で答えの形を絞る
- `scripts/lib/` と `scripts/hooks/` は編集しない。更新は `${CLAUDE_SKILL_DIR}/scripts/build/scaffold.sh --dest <skill-dir> --update-lib` で行う

ask-command の契約・プリセット・環境変数は `references/build/contract.md` にある。

### Step 5: 検証する

聞く工程ごとに `<fixtures-dir>/<質問 ID>.json` に答えの例を置き、script をそのまま実行する。

```bash
${CLAUDE_SKILL_DIR}/scripts/check/check-workflow-skill.sh --dest <skill-dir> --name <workflow-name> --smoke <fixtures-dir>
```

`OK check-workflow-skill` が出るまで直す。そのあとの description の調整や評価は skill-creator の手順で行う。

## 同梱物

いつ見るか (工程) で分け、その下を種類で分けている。

| いつ | パス | 中身 |
|---|---|---|
| Step 1 工程を分ける | `references/design/design-guide.md` | 工程の分け方・聞き方の選び方・質問と schema の書き方 |
| | `references/design/approaches.md` | この形に決めた理由 (ほかの方式との比較)。ユーザに理由を聞かれたときに読む |
| Step 3〜4 作る | `scripts/build/scaffold.sh` | 既存の skill にワークフロー CLI 一式を足す・lib を更新する |
| | `references/build/contract.md` | ask-command の契約・プリセット・環境変数・ログの置き場 |
| | `assets/build/` | `scaffold.sh` が生成先にコピーするもの (`lib/ask-agent.sh`・`lib/stop-pending-check.sh`・`template/`)。直接は読まない |
| Step 5 検証する | `scripts/check/check-workflow-skill.sh` | 生成物の検査と fixture を使った通し実行 |
| この skill 自体を直すとき | `scripts/maintain/test-ask-agent.sh` | `assets/build/lib/ask-agent.sh` のテスト |
