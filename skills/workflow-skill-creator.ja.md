# workflow-skill-creator

[English](./workflow-skill-creator.md)

大きなワークフローを持つ skill を作る Claude Code スキル。
作る skill では、ワークフローの外枠を script が毎回同じ手順で進め、判断が要る工程と失敗した工程だけ script から agent に質問する。
ワークフローの script が守るべきことを言語に依らない仕様にまとめ、bash・python・node の実装と、仕様を守っているかを CLI の外から確かめる検査を同梱する。
skill そのものの作り方は anthropics/skills の skill-creator に任せる。

## インストール

```sh
gh skill install tbsten/skills workflow-skill-creator
```

前提: この skill に同梱の script は bash と jq で動く。生成した skill の実行に要るものは言語ごとに違う。

- bash 実装は bash と jq
- python 実装は python3 (3.9 以上)。標準ライブラリだけで動く
- node 実装は node (18 以上)。依存パッケージは無い

agent に聞くときに呼び出し元のセッションを fork する場合は (後述の `{CLAUDE_DEFAULT}`)、Claude Code v2.1.132 以降が要る。

## 使い方

AI に次のように頼む。

- 「リリース作業を skill にしたい。決まった処理は script にして、判断だけ agent にさせたい」
- 「この script の途中で LLM に分類させたい」
- 「script が失敗したら止まるのではなく、agent にどうするか聞くようにしたい」

AI はまず工程表を作って確認を取る。工程表には次の 3 つを書く。

- 各工程を script で処理するか、agent に聞くか
- 失敗したときに agent に変えさせてよい値
- 実装の言語

そのあと skill-creator で SKILL.md を作り、同梱の `scaffold.sh` でワークフロー CLI の雛形を置く。
最後に、工程を実装して `conformance.sh` で検査する。

## 何をするか

生成される skill では、ワークフローの順番・分岐・失敗時の扱いを script が決める。
agent は script から呼ばれて、判断の要る質問と、工程が失敗したときの「どうするか」に JSON で答えるだけになる。

```mermaid
sequenceDiagram
    participant U as 呼び出し元の agent
    participant W as ワークフロー script
    participant A as ask-command (回答役の agent)
    U->>W: scripts/NAME.py などを実行
    W->>W: 決定的な工程 (列挙・加工)
    W->>A: 質問と JSON Schema
    A-->>W: 答えの JSON
    W->>W: 検証 (形が違えば聞き直す)
    W->>W: 決定的な工程が失敗
    W->>A: 何をしていて、どんなエラーになったか
    A-->>W: retry / retry_with / skip / abort / fix_workflow
    W-->>U: 結果の JSON・終了コード
```

「質問を返して exit し、agent が答えを付けて再実行する」方式では、agent が再実行しなかったり script を使わずに独自に進めたりすると、ワークフローがそこで止まる。
そのため、script が主導権を持ったまま agent を起動して答えを待つ形にしている。

### 聞き方 (ask-command)

聞き方は呼び出し側が `--ask-command` で差し替えられる。

| 値 | 動き |
|---|---|
| `{CLAUDE_DEFAULT}` | 呼び出し元の Claude Code セッションを fork して聞く。fork できなければ文脈なしで聞く |
| `{CLAUDE_NO_CONTEXT}` | 文脈なしの `claude -p` で聞く |
| `{HUMAN}` | 端末で人に聞く |
| `{PARENT}` | 呼び出し元の agent 自身に答えさせる。agent が答える前にターンを終えようとしたら、Stop hook がそれを止める |
| `{FIXTURE:dir}` | `dir/<質問 ID>.json` を答えにする (テスト用) |
| 独自コマンド | `{PROMPT_FILE}` を読み、答えの JSON を `{OUTPUT_FILE}` に書くコマンド |

Claude 系のプリセットは読み取り系のツール (Read・Grep・Glob) しか許可しない。
答えは schema の `required` `enum` `pattern` などで検査し、違反すれば理由を付けて聞き直す。
質問・プロンプト・答えは `.wf/asks/` に、工程ごとの結果とエラーは `.wf/steps/` に残る。

### 失敗したときの相談

工程が失敗すると、script はすぐ異常終了せず、何をしていてどんなエラーになったかを agent に渡して次から選ばせる。

| action | script がすること |
|---|---|
| `retry` | 同じ値でやり直す |
| `retry_with` | 工程が「変えてよい」と宣言した値 (params) だけを変えてやり直す。値は正規表現で検査する |
| `skip` | 工程を飛ばす。飛ばしてよいと宣言した工程だけ選べる |
| `abort` | 終了コード 1 で止まる |
| `fix_workflow` | 直し方を `.wf/diagnosis.json` に残し、終了コード 5 で止まる。呼び出し元がユーザーの承認を得て script を直す |

agent に任意のコマンドは実行させない。選べる action と変えてよい値は script 側が決める。

### エントリーポイント

エントリーポイントのファイルは、開いた人がすぐ全体像をつかめるようにする。
冒頭のコメントにワークフロー全体のフロー図を書き、本体は工程を順に呼ぶ行だけにする。
工程の中身や util は `scripts/steps/` に分ける。

```python
"""
flow:begin
  collect (script: 対象の Markdown を列挙)
    └─▶ decide (ask: decide-example ─ 最初に整理するファイルを 1 つ選ぶ)
          └─▶ apply (script: 選んだファイルを報告)

  どの工程も失敗したら recover-<工程> で agent に相談
    ─▶ retry / retry_with (params を変える) / skip / abort (終了 1) / fix_workflow (終了 5)
flow:end
"""
wf.setup(description="demo-flow")

wf.step("collect", collect.run, desc="対象の Markdown を列挙する", params={"BASE": ("main", r"^[A-Za-z0-9/_.-]+$")})
wf.step("decide", decide.run, desc="最初に整理するファイルを agent に選ばせる")
result = wf.step("apply", apply.run, desc="選んだファイルを報告する")

wf.done(result)
```

## 同梱物

上の階層は種類 (`references` `scripts` `impl`) で分け、`references` と `scripts` はその下を使う時期で分けている。時期は次の 4 つで、Step は SKILL.md の手順の番号である。

- `design` — 工程を分けるとき (Step 1)
- `spec` と `build` — 雛形を置いて工程を実装するとき (Step 3〜4)
- `check` — 生成した skill を検証するとき (Step 5)
- `maintain` — この skill 自体を直すとき

```
workflow-skill-creator/
├── SKILL.md
├── references/
│   ├── design/
│   │   ├── design-guide.md        # 工程の分け方・失敗時の相談の決め方・言語の選び方
│   │   └── approaches.md          # この形に決めた理由
│   └── spec/
│       └── workflow-cli.md        # 言語に依らない仕様 (MUST / SHOULD)
├── scripts/
│   ├── build/scaffold.sh          # 既存の skill にワークフロー CLI の雛形を足す・lib を更新する
│   ├── check/conformance.sh       # 仕様を守っているかを CLI の外から確かめる
│   └── maintain/check-impls.sh    # 全言語の実装に conformance を当てる
├── impl/                          # scaffold.sh が生成先にコピーする実装
│   ├── bash/                      # lib/wf.sh・エントリーポイントと steps の雛形・単体テスト
│   ├── python/                    # lib/wf.py・エントリーポイントと steps の雛形
│   ├── node/                      # lib/wf.mjs・エントリーポイントと steps の雛形
│   └── shared/                    # Stop hook・SKILL.md の「実行」の節・schema の例
└── evals/                         # skill-eval 用のテストケースと発火テスト
```

## 検証状況

Claude Code 2.1.334・bash 5・jq 1.7・Python 3.13・Node.js 22 (Linux) で確かめたもの:

- bash・python・node の 3 実装が `conformance.sh` の 24 項目を通る
- bash 実装のライブラリの単体テスト 17 件が通る
- 本物の `claude` を使うと、3 実装とも fork した回答役が呼び出し元の会話を踏まえて答える
- 存在しないブランチ名で工程が失敗すると、agent が `retry_with` で正しいブランチ名に直し、最後まで進む (3 実装)
- 工程の script のバグで落ちると、agent が `fix_workflow` を選び、直し方を残して終了コード 5 で止まる (3 実装)
- python 版・node 版が jq の無い環境で動く
- `{PARENT}` で Stop hook がターンの終了を止める (bash 実装)
- `{HUMAN}` で疑似端末から答えられる (bash 実装)

## 前提条件・既知の制約

- Codex など Claude Code 以外の agent を独自コマンドで使う形は、まだ確かめていない
- 独自コマンドは `bash -o pipefail -c` で実行するので、どの言語の実装でも bash が要る
- fork は聞くたびに会話全体を読み直すので重い。質問の多いワークフローでは no-context を基本にする
- Stop hook は `.claude/settings.json` か `claude --settings` で登録する。クラウドの Claude Code のように project の設定を読まない環境では `--settings` を使う
