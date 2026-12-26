---
name: workflow-skill-creator
description: >
  大きなワークフローを持つ Agent Skill を、「外枠は CLI (script) が決定的に進め、判断が要る工程と
  失敗した工程だけ CLI から agent に質問する」形で作る。言語に依らない仕様 (引数・終了コード・ask-command の契約・
  答えの検証と聞き直し・失敗時の相談・1 行 1 工程で読めるエントリーポイント) を守らせ、bash / python / node の実装と雛形、
  仕様を外から確かめる conformance 検査を同梱する。skill 作成の基本は anthropics/skills の skill-creator に任せる。
  Use when requested: "ワークフローの skill を作りたい", "決定的な処理を script にした skill",
  "CLI から agent に質問したい", "script の途中で LLM に判断させたい", "ask-command", "外枠を CLI で制御したい",
  "agent が再実行してくれない", "script が失敗したら agent に相談させたい", "workflow skill creator".
metadata:
  status: Experimental
  group: Agent / Skill 開発
---

# workflow-skill-creator

ワークフローの外枠を CLI が握り、判断が要る工程と失敗した工程だけ agent に聞く skill を作る。
skill そのものの作り方 (SKILL.md・description・評価と改善の回し方) は skill-creator に従い、この skill はその上に載せる設計・仕様・道具だけを扱う。

## 検証状況

Claude Code 2.1.334・bash 5・jq 1.7・Python 3.13・Node.js 22 (Linux) で次を実際に動かして確かめた。

- bash・python・node の 3 実装が `scripts/check/conformance.sh` の 25 項目を通る (`scripts/maintain/check-impls.sh`)
- 3 実装とも、途中の `finish` で後ろの工程に進まず終わる・`step` と書いた工程が agent に聞くと 2 で終わる・工程の本体が無いと 2 で終わる (同じ script)
- bash 実装のライブラリ単体テスト (`impl/bash/test/test-wf.sh`、25 件)
- 本物の `claude` で、3 実装とも次のとおり動く
  - `{CLAUDE_DEFAULT}` で呼び出し元のセッションを fork して答える
  - 工程の失敗 (存在しないブランチ名) を相談すると `retry_with` で引数を直して最後まで進む
  - script のバグで落ちると `fix_workflow` を選び、終了コード 5 と直し方を残して止まる
- python 版・node 版が jq の無い PATH で動く
- `{PARENT}` で Stop hook がターンの終了を止める (bash 実装を `claude -p --settings` で確認)
- `{HUMAN}` (bash 実装を疑似端末から入力して確認)

Codex など Claude Code 以外の agent を独自コマンドで使う形は確かめていない。

## 前提

- skill-creator を使える状態にする。skill として入っていればそれを使い、無ければ https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md を読んで従う
- この skill の道具 (`scaffold.sh` `conformance.sh`) は bash で動き、conformance.sh は jq も使う
- 生成した skill の実行に要るもの: bash 実装は bash と jq、python 実装は python3 (3.9 以上)、node 実装は node (18 以上)。`{CLAUDE_DEFAULT}` で fork するには Claude Code v2.1.132 以降

## 手順

### Step 1: 工程を分ける

`references/design/design-guide.md` を読み、ユーザと一緒にワークフローを工程表にする。各工程について次を決め、表にしてユーザの承認を得る。

- 種別: script で決定的に処理するか、agent に聞くか
- 聞く工程なら: 質問の ID、答えの JSON schema、呼び出し元の文脈が要るか (要らなければ no-context)
- 失敗したときに agent に変えさせてよい値 (params) と、飛ばしてよい工程か
- 実装の言語 (bash / python / node)。ユーザの指定が無ければ、生成先のプロジェクトで使っている言語に合わせる

ユーザに「なぜ agent に再実行させないのか」と聞かれたら `references/design/approaches.md` を読んで答える。

### Step 2: skill の土台を skill-creator で作る

skill-creator の手順で SKILL.md (name・description・概要) を作る。工程の中身は SKILL.md に書かない。Step 3 で足す CLI が工程の正本になる。

### Step 3: ワークフロー CLI の雛形を置く

script を読解・書き換え・再実装せず、そのまま実行する。

```bash
${CLAUDE_SKILL_DIR}/scripts/build/scaffold.sh --dest <skill-dir> --name <workflow-name> --lang <bash|python|node>
```

エントリーポイント `scripts/<workflow-name>.<拡張子>`・`scripts/steps/`・`scripts/lib/`・schema の例・Stop hook が置かれ、SKILL.md の末尾に「実行」の節が足される。
`OK scaffold` が出れば成功。

### Step 4: 工程を実装する

`references/spec/workflow-cli.md` (守るべき仕様) を読み、Step 1 の工程表どおりに書き換える。API は `scripts/lib/` の冒頭のコメントにある (bash は `wf.sh`、python は `flow.py`、node は `flow.mjs`)。

- エントリーポイントは、`flow:begin`〜`flow:end` の間に工程を 1 行ずつ並べるだけにする。1 行は「`step` (script で進める) か `ask` (agent に聞く)」と工程 ID だけで、流れをコメントの図でもう一度書かない
- 工程の説明・params・skippable は、フローの行に書かず `scripts/steps/<工程 ID>.<拡張子>` に本体と並べて書く。工程の中身・util・質問の本文・分岐の条件・固有の引数 (`steps/args.<拡張子>`) も `scripts/steps/` に置く
- 雛形の例 (工程 `collect` `decide` `apply` と `schemas/decide-example.json`) は、書き方の手本にしたら消して置き換える
- 工程の中の agent への質問はライブラリの ask (bash は `wf_ask`) で行い、`claude -p` などを直接呼ばない
- 想定内の失敗は工程の中で処理し、処理しきれない失敗は例外・非 0 終了にして相談に回す
- params の値は必ず正規表現で絞る。agent に任意のコマンドや引数を渡させない
- schema は `scripts/schemas/` に置き、`required` と `enum` で答えの形を絞る
- `scripts/lib/` と `scripts/hooks/` は編集しない。更新は `scaffold.sh --dest <skill-dir> --update-lib` で行う

### Step 5: 検証する

聞く工程ごとに `<fixtures-dir>/<質問 ID>.json` に答えの例を置き、検査 script をそのまま実行する。
ワークフローはカレントディレクトリで実行されるので、副作用のある工程は `--args '--dry-run'` などで止める。

```bash
${CLAUDE_SKILL_DIR}/scripts/check/conformance.sh --skill-dir <skill-dir> --cmd '<実行コマンド>' --fixtures <fixtures-dir>
```

`<実行コマンド>` は Step 3 の出力の `run:` の行 (`${CLAUDE_SKILL_DIR}` を `<skill-dir>` に読み替える)。
`OK conformance` が出るまで直す。`NG` の行の下に直し方がある。
そのあとの description の調整や評価は skill-creator の手順で行う。

## 同梱物

いつ見るか (工程) で分け、その下を種類で分けている。

| いつ | パス | 中身 |
|---|---|---|
| Step 1 工程を分ける | `references/design/design-guide.md` | 工程の分け方・聞き方と失敗時の相談の決め方・質問と schema の書き方 |
| | `references/design/approaches.md` | この形に決めた理由 (ほかの方式との比較) |
| Step 3〜4 作る | `scripts/build/scaffold.sh` | 既存の skill にワークフロー CLI 一式を足す・lib を更新する |
| | `references/spec/workflow-cli.md` | 言語に依らない仕様 (MUST / SHOULD) |
| | `impl/<言語>/` | `scaffold.sh` が生成先にコピーする実装 (lib・エントリーポイントと steps の雛形)。直接は読まない |
| | `impl/shared/` | 言語に依らない Stop hook・SKILL.md の「実行」の節・schema の例 |
| Step 5 検証する | `scripts/check/conformance.sh` | 仕様を守っているかを CLI の外から確かめる |
| この skill 自体を直すとき | `scripts/maintain/check-impls.sh` | 全言語の実装に conformance を当てる |
| | `impl/bash/test/test-wf.sh` | bash 実装のライブラリ単体テスト |
