# ask-command の契約

## 聞き方の決まり方

`ask_init` は次の順で聞き方を決め、決まった内容を stderr に `[ask] mode=... source=...` として出す。

1. ワークフローの `--ask-command` 引数
2. 環境変数 `WF_ASK_COMMAND`
3. 自動判定: `CLAUDE_CODE_SESSION_ID` か `CLAUDECODE=1` があれば `{CLAUDE_DEFAULT}`、端末から実行されていれば `{HUMAN}`、どちらでもなければ終了コード 2 で止まる

## プリセット

| 値 | 動き |
|---|---|
| `{CLAUDE_DEFAULT}` | fork できれば `{CLAUDE_FORK}`、できなければ `{CLAUDE_NO_CONTEXT}` |
| `{CLAUDE_FORK}` | `claude -p --resume "$CLAUDE_CODE_SESSION_ID" --fork-session` で呼び出し元セッションを複製して聞く |
| `{CLAUDE_NO_CONTEXT}` | 文脈なしの `claude -p` で聞く |
| `{HUMAN}` (または `-`) | 端末で人に聞く |
| `{PARENT}` | `ASK` 行を出し、呼び出し元の agent が `out.json` を書くのを待つ |
| `{FIXTURE:dir}` | `dir/<質問 ID>.json` を答えにする (テスト用) |

Claude 系のプリセットはどれも `--allowedTools Read,Grep,Glob` で、ファイルの変更やコマンド実行をさせない。
展開後のコマンドはワークフローの `--list-presets` で見られる。

fork の注意点:

- 子は親の会話を丸ごと受け継ぐので、親と同じワークフローを始めようとしうる。ライブラリはプロンプトの先頭で「ワークフローを実行せず質問だけに答える」と指示し、ツールも絞っている
- 親の履歴は「ワークフローを呼ぶ Bash が結果待ち」の状態で fork される。この状態からの再開は Claude Code の版によって挙動が変わりうるので、最初に一度試す
- `ask_agent --no-context` の質問は、`{CLAUDE_DEFAULT}` でも fork せずに聞く

## 独自コマンドの契約

プリセット以外の値は、`bash -o pipefail -c` で実行するコマンドのテンプレートとして扱う。

| プレースホルダ | 中身 | 用意する側 |
|---|---|---|
| `{PROMPT_FILE}` | 指示・背景・質問・schema をまとめたプロンプト | ライブラリ |
| `{SCHEMA_FILE}` | 答えの JSON Schema | ライブラリ |
| `{OUTPUT_FILE}` | 答えの JSON (必須) | コマンド |
| `{ASK_ID}` | 質問 ID | ライブラリ |
| `{ASK_DIR}` | この質問の記録ディレクトリ | ライブラリ |

- 置き換えられるのはライブラリが作ったパス (シェル用にクォート済み) と、英数字だけの ID だけである。質問本文はコマンド文字列に入らない
- コマンドは終了コード 0 で終わり、`{OUTPUT_FILE}` に答えを書く。コードフェンスで囲まれていても受け付ける
- `WF_ASK_TIMEOUT` 秒で打ち切る

例 (モデルを軽いものに変える):

```bash
--ask-command='claude -p --model haiku --allowedTools Read < {PROMPT_FILE} > {OUTPUT_FILE}'
```

Claude Code 以外の agent でも、`{PROMPT_FILE}` を読んで `{OUTPUT_FILE}` に JSON を書くコマンドなら使える。フラグは手元の agent の `--help` で確かめ、`{FIXTURE:dir}` ではなく実物で一度通す。

## 検証と聞き直し

- 答えが JSON として読めない、`required` のキーが無い、`enum` に無い値がある場合は、理由をプロンプトの末尾に付けて聞き直す
- 聞き直しは `WF_ASK_RETRIES` 回まで。それでも駄目なら `ask_agent` は 4 を返す
- 開始直後の `ask_preflight` が `{"ok": true}` を返させて疎通を確かめる (`{HUMAN}` と `{PARENT}` では省略)

## 環境変数

| 変数 | 既定 | 意味 |
|---|---|---|
| `WF_ASK_COMMAND` | なし | `--ask-command` を省略したときの聞き方 |
| `WF_CONTEXT_FILE` | なし | 毎回のプロンプトに「背景」として付けるファイル |
| `WF_STATE_DIR` | `.wf` | 状態とログの置き場 |
| `WF_ASK_TIMEOUT` | `600` | 1 回の質問の待ち時間 (秒) |
| `WF_ASK_RETRIES` | `2` | 聞き直しの回数 |
| `WF_ASK_POLL_INTERVAL` | `2` | `{PARENT}` で答えを確かめる間隔 (秒) |
| `WF_RUN_ID` | 日時と PID | ログを分ける実行 ID |

## ログの置き場

```
$WF_STATE_DIR/asks/<run-id>/<連番>-<質問 ID>/
├── question.md   # ワークフローが渡した質問本文
├── schema.json
├── prompt.md     # 実際に渡したプロンプト
├── out.json      # 受け取った答え (そのまま)
├── answer.json   # 検証を通った答え
├── command.log   # ask-command の stdout / stderr
└── pending       # {PARENT} で回答待ちの間だけある (中身は待っている PID)
```

## {PARENT} モードと Stop hook

`{PARENT}` は、呼び出し元の agent 自身に答えさせる方式である。ワークフローはバックグラウンドで実行し、`ASK <id>: <prompt.md> を読み、答えの JSON を <out.json> に書く` の行が出たら、agent がそのとおりにする。

agent が答えずにターンを終えないよう、`scripts/hooks/stop-pending-check.sh` を Stop hook に登録する。回答待ちの質問があり、待っているプロセスが生きている間は、ターンの終了を止めて質問のパスを伝える。

```json
{
  "hooks": {
    "Stop": [{ "hooks": [{ "type": "command", "command": ".claude/skills/<skill>/scripts/hooks/stop-pending-check.sh" }] }]
  }
}
```

それでも答えが来なければ `WF_ASK_TIMEOUT` で打ち切られ、聞き直しを経て 4 で終わる。
