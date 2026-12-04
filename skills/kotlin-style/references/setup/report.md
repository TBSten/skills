# setup レポート

プロジェクトに入れておきたいもののうち、足りないものを一覧にして、ユーザーが選んだものを入れる手順。レビューのときは読まない。

script を読解・書き換え・再実装せず、そのまま実行する。

| 頼まれたこと | 進むところ |
|---|---|
| 足りないものの一覧が欲しい (「setup レポートを出して」「何が足りないか調べて」) | Step 1 |
| 「kotlin-style skill の setup を実行して。」で始まる依頼 (レポートでコピーしたプロンプト) | Step 3 |

## Step 1: レポートを作る

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/setup_report.py report <プロジェクトのルート>
```

- 項目ごとの状態と根拠が出て、最終行が `OK setup-report: due=<足りない数> (<id,...>) ok=… dismissed=… out=<HTML の path>` になる
- 状態は `missing` (無い)・`partial` (一部だけ)・`update` (同梱のものと違う)・`ok`・`na` (このプロジェクトには関係ない)
- script は `<プロジェクト>/.claude/kotlin-style-setup.json` に、レポートを出した skill の版と「今後は出さない」項目を書く。HTML は `<プロジェクト>/build/kotlin-style/` に出る (`--out` で変えられる)
- 終了コード 2 のときは、stderr の指示に従って引数を直す

## Step 2: レポートを見せて、選んでもらう

- `out=` の HTML をユーザーに見せる。手元の環境なら `open <path>` (macOS) か `xdg-open <path>` (Linux) で開く。開けない環境では、ファイルを渡すか path を伝える
- 足りない項目の数と、「入れたいものを選んで『プロンプトをコピー』を押し、貼り付けて送る」ことを 1〜2 文で伝える
- 項目を入れ始めない。選ぶのはユーザーなので、ここで終える

## Step 3: 選ばれたものを入れる

プロンプトは次の形をしている。節は、選ばれたものがあるときだけ付く。

```text
kotlin-style skill の setup を実行して。

プロジェクト: /path/to/project
入れるもの:
- preview-root (tier=2)
- ktlint-editorconfig
今後は出さないもの:
- kotest
また出すもの:
- android-config-object
```

1. 「今後は出さないもの」があれば `python3 ${CLAUDE_SKILL_DIR}/scripts/setup_report.py dismiss <プロジェクト> <id...>`、「また出すもの」があれば同じ形で `restore` を実行する
2. 「入れるもの」を上から 1 つずつ入れる。入れ方は次の表のとおりで、選ばれた項目のファイルだけを読む

| id | 入れ方 |
|---|---|
| `preview-root` | `${CLAUDE_SKILL_DIR}/references/preview-root/setup.md` に従う。tier は `(tier=N)` の値を使い、tier の確認は省く |
| `ktlint-editorconfig` | `python3 ${CLAUDE_SKILL_DIR}/scripts/setup_report.py apply <プロジェクト> ktlint-editorconfig` を実行する |
| `all-warnings-as-errors` | `${CLAUDE_SKILL_DIR}/references/setup/all-warnings-as-errors.md` に従う |
| `android-config-object` | `${CLAUDE_SKILL_DIR}/references/setup/android-config-object.md` に従う |
| `kotest` | `${CLAUDE_SKILL_DIR}/references/setup/kotest.md` に従う |

- 表に無い id は入れず、報告に書く
- 1 つ入れるたびにビルドが通る状態を保つ。ある項目で止まったら、その項目の変更を戻して次へ進み、理由を報告に書く

## Step 4: 確かめて報告する

Step 1 の `report` をもう一度実行し、入れた項目が `ok` になったことを確かめる。`ok` にならなければ、出力の根拠の行を読んで直す。

報告には次を書く。

- 項目ごとの結果: 入れた・今後は出さないにした・入れられなかった (理由)
- 変えたファイルと、ビルド・テストを実行した結果。実行できなかったものは、できなかったと書く
- まだ足りない項目があれば、その数 (`due=`)
