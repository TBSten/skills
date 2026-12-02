# workflow-skill-creator

[English](./workflow-skill-creator.md)

大きなワークフローを持つ skill を、「外枠は script が決定的に進め、判断が要る工程だけ script から agent に質問する」形で作る Claude Code スキル。
skill そのものの作り方は anthropics/skills の skill-creator に任せ、その上に工程の分け方・agent への聞き方・答えの検証・雛形と検査 script を足す。

## インストール

```sh
gh skill install tbsten/skills workflow-skill-creator
```

前提: bash と jq。呼び出し元のセッションを fork して聞くには Claude Code v2.1.132 以降が要る。

## 使い方

AI に次のように頼む。

- 「リリース作業を skill にしたい。決まった処理は script にして、判断だけ agent にさせたい」
- 「この script の途中で LLM に分類させたい」
- 「agent が手順どおりに script を再実行してくれないので、外枠を CLI で握りたい」

AI はまず工程表 (各工程を script で処理するか agent に聞くか) を作って確認を取る。
そのあと skill-creator で SKILL.md を作り、同梱の `scaffold.sh` でワークフロー CLI 一式を足す。
最後に、工程を実装して `check-workflow-skill.sh` で検査する。

## 何をするか

生成される skill では、ワークフローの順番・分岐・失敗時の扱いを script が決める。
agent は script から呼ばれて、判断の要る質問に JSON で答えるだけになる。

```mermaid
sequenceDiagram
    participant U as 呼び出し元の agent
    participant W as ワークフロー script
    participant A as ask-command (回答役の agent)
    U->>W: scripts/NAME.sh を実行
    W->>W: 決定的な工程 (列挙・加工)
    W->>A: 質問と JSON Schema
    A-->>W: 答えの JSON
    W->>W: 検証 (形が違えば聞き直す)
    W->>W: 決定的な工程 (適用)
    W-->>U: 結果の JSON・終了コード
```

「質問を返して exit し、agent が答えを付けて再実行する」方式は、agent が再実行しない・独自に進めると止まる。
そのため、script が主導権を持ったまま agent を起動して答えを待つ形にしている。

### 聞き方 (ask-command)

聞き方は呼び出し側が `--ask-command` で差し替えられる。

| 値 | 動き |
|---|---|
| `{CLAUDE_DEFAULT}` | 呼び出し元の Claude Code セッションを fork して聞く。fork できなければ文脈なしで聞く |
| `{CLAUDE_NO_CONTEXT}` | 文脈なしの `claude -p` で聞く |
| `{HUMAN}` | 端末で人に聞く |
| `{PARENT}` | 呼び出し元の agent 自身に答えさせる。答えずにターンを終えないよう Stop hook で止める |
| `{FIXTURE:dir}` | `dir/<質問 ID>.json` を答えにする (テスト用) |
| 独自コマンド | `{PROMPT_FILE}` を読み、答えの JSON を `{OUTPUT_FILE}` に書くコマンド |

Claude 系のプリセットは読み取り系のツール (Read・Grep・Glob) しか許可しない。
答えは schema の `required` と `enum` で検査し、違反すれば理由を付けて聞き直す。
質問・プロンプト・答えは `.wf/asks/` に残る。

## 同梱物

上の階層は種類 (`references` `scripts` `assets`)、その下は使う時期で分けている。時期は次の 4 つである。

- `design` — 工程を分けるとき (Step 1)
- `build` — 雛形を置いて工程を実装するとき (Step 3〜4)
- `check` — 生成した skill を検証するとき (Step 5)
- `maintain` — この skill 自体を直すとき

```
workflow-skill-creator/
├── SKILL.md
├── references/
│   ├── design/
│   │   ├── design-guide.md        # 工程の分け方・質問と schema の書き方
│   │   └── approaches.md          # この形に決めた理由
│   └── build/
│       └── contract.md            # ask-command の契約・プリセット・環境変数・ログ
├── scripts/
│   ├── build/scaffold.sh          # 既存の skill にワークフロー CLI 一式を足す・lib を更新する
│   ├── check/check-workflow-skill.sh  # 生成物の検査と fixture を使った通し実行
│   └── maintain/test-ask-agent.sh # ask-agent.sh のテスト
├── assets/
│   └── build/                     # scaffold.sh が生成先にコピーするもの
│       ├── lib/ask-agent.sh       # 質問・検証・聞き直しのライブラリ
│       ├── lib/stop-pending-check.sh  # {PARENT} 用の Stop hook
│       └── template/              # workflow script・SKILL.md の「実行」の節・schema の雛形
└── evals/                         # skill-eval 用のテストケースと発火テスト
```

## 検証状況

Claude Code 2.1.334・bash・jq 1.7 (Linux) で確かめたもの:

- `scripts/maintain/test-ask-agent.sh` の 17 件 (偽の claude と偽の ask-command を使う)
- `scaffold.sh` から `check-workflow-skill.sh --smoke` までの通し実行
- 本物の `claude` での `{CLAUDE_NO_CONTEXT}`・`{CLAUDE_DEFAULT}` (fork)・独自コマンド
- `{PARENT}` で Stop hook がターンの終了を止め、agent が答えるとワークフローが進むこと
- `{HUMAN}` (疑似端末から入力)

## 前提条件・既知の制約

- Codex など Claude Code 以外の agent を独自コマンドで使う形は、まだ確かめていない
- fork は聞くたびに会話全体を読み直すので重い。質問の多いワークフローでは `--no-context` を基本にする
- Stop hook は `.claude/settings.json` か `claude --settings` で登録する。クラウドの Claude Code のように project の設定を読まない環境では `--settings` を使う
