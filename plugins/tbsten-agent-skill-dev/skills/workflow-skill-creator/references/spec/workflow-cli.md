# ワークフロー CLI の仕様

どの言語で書いても、ワークフロー CLI はこの仕様を守る。
「MUST」は `scripts/check/conformance.sh` が外から確かめる。「SHOULD」は守ることが望ましいが、検査はしない。
`impl/<言語>/` の実装はこの仕様を満たしている。新しい言語で書くときも、この文書と conformance.sh が正になる。

## 1. 役割の分け方

- 工程の順番・分岐・繰り返し・失敗時の扱いは CLI が決める。agent は CLI から呼ばれて質問に答えるだけである (MUST)
- CLI は「質問を返して exit し、agent が再実行する」形にしない。agent を起動して答えを待つ (MUST)
- agent への質問は、すべて ask の仕組み (§5) を通す。工程の中で `claude -p` などを直接呼ばない (MUST)

## 2. 引数

| 引数 | 意味 | 区分 |
|---|---|---|
| `--ask-command=CMD` (`--ask-command CMD` も可) | 聞き方 (§4) | MUST |
| `--context-file=FILE` | 毎回の質問に付ける背景 | MUST |
| `--state-dir=DIR` | 状態とログの置き場 (既定 `.wf`) | MUST |
| `--list-presets` | プリセットの展開後のコマンドを表示して 0 で終わる | MUST |
| `-h` / `--help` | 使い方を stdout に出して 0 で終わる | MUST |
| 知らない引数 | stderr に理由を出して 2 で終わる | MUST |

ワークフロー固有の引数 (対象のパス・`--dry-run` など) は足してよい。
副作用のある工程 (push・外部 API) は、`--dry-run` などで飛ばせるようにする (SHOULD)。

## 3. ファイルの分け方とエントリーポイント

生成する skill の `scripts/` は次の形にする (MUST)。

```
scripts/
├── <名前>.<拡張子>   # エントリーポイント
├── steps/            # 工程の中身 (1 工程 1 ファイルを基本にする)
├── lib/              # 同梱ライブラリ (編集しない)
├── schemas/          # 答えの JSON Schema
└── hooks/            # {PARENT} 用の Stop hook
```

エントリーポイントは、開いた人が数十秒でワークフローの全体像をつかめるファイルにする。
そのために、流れを図と本体で 2 回書かず、本体そのものをフロー図として読める形にする。

- 工程を呼ぶ行を、`flow:begin` の行と `flow:end` の行 (どちらもコメント) で挟む。挟んだ範囲がフローで、通りうるすべての工程 ID が載っている (MUST。conformance.sh が見る)
- フローは 1 行 1 工程で、上から実行する順に書く。1 行には「種別 (script で進める `step` か、agent に聞く `ask` か) と工程 ID」だけを書く (MUST)
- 工程の説明・params・skippable・質問の本文・util は、フローの行に書かず `steps/` の工程のファイルに置く (MUST。フローの行にあると conformance.sh が警告する)
- 分岐と途中での終了は、名前を付けた条件を使って 1 行で書く。条件の中身は、その値を作る工程のファイルに置く (SHOULD)
- `step` と書いた工程が agent に聞いたら、使い方の誤りとして 2 で終わる。フローを読めば、どの工程が agent に聞くかが必ず分かる (MUST)
- 失敗時の相談の行き先は、フローの中のコメント 1 行で示す (SHOULD)
- フローの外に置くのは、lib の読み込みと引数の受け取りだけにする。フローを除いた長さは 80 行程度まで (SHOULD。超えると conformance.sh が警告する)

フローの例 (bash):

```bash
# flow:begin
step collect-commits
if no_commits; then finish; fi          # 載せるものが無ければここで終わる
ask  classify-commits
step append-changelog
if ! dry_run; then step commit; fi
finish
# どの工程も、失敗したら recover-<工程 ID> で agent に相談する (retry / retry_with / skip / abort / fix_workflow)
# flow:end
```

言語ごとの書き方は、同梱ライブラリの冒頭のコメントにある (bash は `lib/wf.sh`、python は `lib/flow.py`、node は `lib/flow.mjs`)。

## 4. 聞き方 (ask-command)

### 決まり方 (MUST)

1. `--ask-command` 引数
2. 環境変数 `WF_ASK_COMMAND`
3. 自動判定: `CLAUDE_CODE_SESSION_ID` か `CLAUDECODE=1` があれば `{CLAUDE_DEFAULT}`、stdin と stderr が端末なら `{HUMAN}`、どちらでもなければ stderr に理由を出して 2 で終わる

決まった内容は stderr に `[ask] mode=... source=... spec=...` の形で出す (SHOULD)。

### プリセット (MUST)

| 値 | 動き |
|---|---|
| `{CLAUDE_DEFAULT}` | fork できれば `{CLAUDE_FORK}`、できなければ `{CLAUDE_NO_CONTEXT}` |
| `{CLAUDE_FORK}` | `claude -p --resume "$CLAUDE_CODE_SESSION_ID" --fork-session --output-format json --allowedTools Read,Grep,Glob` に prompt を stdin で渡し、出力の JSON の `.result` を答えにする。`is_error` が true なら失敗。fork できない (セッション ID が無い・claude が v2.1.132 より古い) なら 2 で終わる。`.result` の取り出しに外部コマンド (jq など) を要らないようにする (SHOULD) |
| `{CLAUDE_NO_CONTEXT}` | 上から `--resume` と `--fork-session` を除いたもの |
| `{HUMAN}` (または `-`) | 端末 (`/dev/tty`) に prompt を出し、1 行の JSON を読む |
| `{PARENT}` | §7 の手順で呼び出し元の agent に答えさせる |
| `{FIXTURE:dir}` | `dir/<質問 ID>.json` をそのまま答えにする。無ければその質問は失敗 |
| 知らない `{...}` | 2 で終わる |

- Claude 系のプリセットは、ファイルの変更やコマンド実行をさせない (`--allowedTools Read,Grep,Glob`) (MUST)
- `ask --no-context` の質問は、`{CLAUDE_DEFAULT}` でも fork しない (MUST)
- `{FIXTURE:dir}` では疎通確認 (`_preflight`) に `{"ok": true}` を返す (MUST)

### 独自コマンド (MUST)

プリセット以外の値は、`bash -o pipefail -c` で実行するコマンドのテンプレートとして扱う。

| プレースホルダ | 中身 |
|---|---|
| `{PROMPT_FILE}` | 指示・背景・質問・schema をまとめたプロンプト |
| `{SCHEMA_FILE}` | 答えの JSON Schema |
| `{OUTPUT_FILE}` | 答えの JSON を書く先 (コマンドが書く) |
| `{ASK_ID}` | 質問 ID |
| `{ASK_DIR}` | この質問の記録ディレクトリ |

- 置き換えるのは CLI が作ったパス (シェル用にクォートする) と質問 ID だけにする。質問本文をコマンド文字列に入れない
- `{OUTPUT_FILE}` を含まないテンプレートは 2 で終わる
- `WF_ASK_TIMEOUT` 秒で打ち切る

## 5. 質問する (ask)

`ask(ID, SCHEMA, 質問本文, no_context=false)` にあたる関数を用意し、答えの JSON を返す。

- ID は英数字と `_` `.` `-` だけ。それ以外は使い方の誤りとして 2 (MUST)
- 質問のたびに記録ディレクトリ `$WF_STATE_DIR/asks/<run-id>/<3 桁の連番>-<ID>/` を作り、次を置く (MUST)

```
question.md   # 質問本文
schema.json   # 答えの JSON Schema
prompt.md     # 実際に渡したプロンプト (聞き直しのたびに上書き)
out.json      # 受け取った答え (そのまま)
answer.json   # 検証を通った答え
command.log   # ask-command の stdout / stderr (コマンドのときだけ)
pending       # {PARENT} で回答待ちの間だけある。中身は待っている PID
```

- prompt は「回答役であり、ワークフローを実行しない・ファイルを変更しない・JSON だけを出す」指示、`## 背景` (context file があれば)、`## 質問`、`## 答えの JSON Schema`、聞き直しなら `## 前回の答えの問題` の順で作る (SHOULD)
- CLI の開始直後に疎通確認 `_preflight` を 1 回行い、失敗したら 4 で終わる。`{HUMAN}` と `{PARENT}` では省略する (MUST)

### 答えの検証 (MUST)

答えは次の順で検査し、問題があれば理由を `## 前回の答えの問題` に書いて聞き直す。
聞き直しは `WF_ASK_RETRIES` 回まで。それでも駄目なら、その ask は失敗し、CLI は 4 で終わる。

1. JSON として読めること。全体がコードフェンス (```` ``` ````) で囲まれていれば外してから読む
2. schema の次のキーワードを満たすこと。これ以外のキーワードは無視してよい
   - `type` (`object` `string` `number` `integer` `boolean` `array`)
   - `required`
   - `enum`
   - `pattern` (文字列。部分一致でなく、パターンに `^` `$` を書いた側の意図どおりに検索する)
   - `properties` (入れ子にも同じ検査を当てる)
   - `additionalProperties: false`

## 6. 工程の実行と、失敗したときの相談

工程は step の仕組みで実行する。工程の中の処理が失敗したとき、CLI はすぐ異常終了せず、agent に「どうするか」を聞く。

### step の宣言 (MUST)

エントリーポイントから `step ID` / `ask ID` の形で呼べる関数を用意する。
工程 ID から `steps/` の工程のファイルを決まった規則で探し、そこに書かれた次の項目を読んで実行する。

| 項目 | 意味 | 書く場所 |
|---|---|---|
| ID | 工程の ID (質問 ID と同じ文字種) | エントリーポイントのフローの行 |
| 種別 | script で進める (`step`) か、agent に聞く (`ask`) か | エントリーポイントのフローの行 |
| 処理 | 工程の本体。失敗は例外・非 0 終了で表す | 工程のファイル |
| 説明 | 何をしている工程か。agent への相談に使う | 工程のファイル |
| params | agent が変えてよい値。名前・今の値・許す形 (正規表現) の組 | 工程のファイル |
| skippable | 飛ばしても後の工程が成り立つときだけ true | 工程のファイル |

- 工程の本体が見つからないときは、探した場所を stderr に出して 2 で終わる
- 結果を出して終える `finish` を用意する。フローの途中の行から呼ばれても、後ろの工程に進まずその場で 0 で終わる

- 工程を始めるたびに `$WF_STATE_DIR/steps/<run-id>/<3 桁の連番>-<ID>/` を作り、試行ごとの stderr や例外を `attempt-<n>.log` に、最後の結果 (`done` `skipped` `failed`) を `status` に書く
- 想定内の失敗 (対象が 0 件など) は工程の中で処理する。相談に回すのは処理しきれなかった失敗である
- params の値は、処理の中で必ず正規表現で検査済みの値として使う。agent に任意のコマンドや任意の引数を渡させない

### 相談の流れ (MUST)

処理が失敗したら、質問 ID `recover-<工程 ID>` で ask する。

- 質問本文に、工程の説明・何回目か・失敗した処理 (関数名やコマンド)・今の params と許す形・終了コードや例外・stderr の末尾 (50 行まで)・作業ディレクトリのパスを書く
- 答えの schema は次の形で、`action` の enum は工程に応じて絞る (`retry_with` は params があるときだけ、`skip` は skippable のときだけ)

```json
{
  "type": "object",
  "required": ["action", "reason"],
  "properties": {
    "action": { "enum": ["retry", "retry_with", "skip", "abort", "fix_workflow"] },
    "reason": { "type": "string" },
    "params": { "type": "object", "additionalProperties": false,
                "properties": { "<名前>": { "type": "string", "pattern": "<許す形>" } } },
    "fix_hint": { "type": "string" }
  }
}
```

| action | CLI がすること |
|---|---|
| `retry` | 同じ params で処理をやり直す |
| `retry_with` | 答えの `params` で上書きしてやり直す (検証済みの値だけが来る) |
| `skip` | その工程を飛ばして次に進む。stderr に `[step] skipped <ID>` を出す |
| `abort` | 1 で終わる |
| `fix_workflow` | ワークフローの直しが要る。`$WF_STATE_DIR/diagnosis.json` に `{"step", "error", "reason", "fix_hint"}` を書き、stderr に `NEEDS_FIX <diagnosis.json のパス>` を出して 5 で終わる |

- 相談は 1 工程につき `WF_RECOVER_MAX` 回まで。超えたら 1 で終わる
- 相談の ask が失敗したら (§5 の検証で駄目だったら) 4 で終わる
- 相談に答える agent はファイルを変更できない。直すのは呼び出し元 (§9 の終了コード 5) の仕事である

### 失敗の注入 (MUST)

検証のため、環境変数 `WF_FAIL_STEP=<工程 ID>` があれば、その工程の 1 回目の実行を処理の前に失敗させる。
stderr には `injected failure` を出す。2 回目以降は普通に実行する。

## 7. {PARENT} モード (MUST)

- 回答待ちの間、記録ディレクトリに `pending` (中身は待っているプロセスの PID) を置く
- stderr に `ASK <ID>: <prompt.md のパス> を読み、答えの JSON を <out.json のパス> に書く` の 1 行を出す
- `out.json` が JSON として読めるようになるまで `WF_ASK_POLL_INTERVAL` 秒ごとに確かめ、`WF_ASK_TIMEOUT` 秒で打ち切る。終わったら `pending` を消す
- 同梱の Stop hook (`impl/shared/stop-pending-check.sh`) は、この `pending` を見て呼び出し元のターン終了を止める。言語に依らず使える

## 8. 出力

- stdout の最後の行は、結果を表す 1 行の JSON object にし、`status` キーを持たせる (完了なら `"done"`) (MUST)
- 経過・ログは stderr に出す (MUST)

## 9. 終了コード (MUST)

| コード | 意味 | 呼び出し元がすること |
|---|---|---|
| 0 | 完了 | stdout の最後の JSON を報告する |
| 1 | エラー (相談の結果 abort を含む) | stderr から原因を調べて報告する |
| 2 | 使い方の誤り | 引数を直して実行し直す |
| 4 | agent から有効な答えを得られなかった | `asks/` の記録を見て原因を報告する |
| 5 | ワークフローの直しが要る | `diagnosis.json` を読み、ユーザの承認を得てワークフローを直し、実行し直す |

## 10. 環境変数

| 変数 | 既定 | 意味 | 区分 |
|---|---|---|---|
| `WF_ASK_COMMAND` | なし | `--ask-command` を省略したときの聞き方 | MUST |
| `WF_CONTEXT_FILE` | なし | `--context-file` と同じ | MUST |
| `WF_STATE_DIR` | `.wf` | `--state-dir` と同じ | MUST |
| `WF_ASK_TIMEOUT` | `600` | 1 回の質問の待ち時間 (秒) | MUST |
| `WF_ASK_RETRIES` | `2` | 答えの聞き直しの回数 | MUST |
| `WF_ASK_POLL_INTERVAL` | `2` | `{PARENT}` で答えを確かめる間隔 (秒) | MUST |
| `WF_RECOVER_MAX` | `2` | 1 工程あたりの失敗の相談の回数 | MUST |
| `WF_FAIL_STEP` | なし | 失敗を注入する工程 ID | MUST |
| `WF_RUN_ID` | 日時と PID | 記録を分ける実行 ID | SHOULD |

## 11. 長いワークフロー (SHOULD)

- 工程ごとの成果物を `$WF_STATE_DIR/work/` に書き、工程の先頭で「成果物があれば飛ばす」ようにして、途中で落ちても再開できるようにする
- 生成した skill の SKILL.md には、時間が掛かるときはバックグラウンドで実行するよう書く

## 12. 生成した skill の SKILL.md に書くこと (MUST)

- CLI を「読解・書き換え・再実装せず、そのまま実行する」こと
- 実行コマンド (例: `python3 ${CLAUDE_SKILL_DIR}/scripts/<名前>.py --ask-command='{CLAUDE_DEFAULT}'`)
- `--ask-command` の渡し方 (Claude Code・ほかの agent・`{PARENT}` のとき)
- §9 の終了コードの表 (5 を含む)

`scripts/build/scaffold.sh` が足す「実行」の節は、これを満たしている。
