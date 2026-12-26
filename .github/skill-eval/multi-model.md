# skill-eval multi-model (複数モデル評価)

skill を各社のいちばん小さいモデル (claude haiku・codex・agy の Gemini) に使わせ、決まった採点の点と、読ませた skill の量を測る。道具は [`scripts/skill-eval/multi-model.py`](../../scripts/skill-eval/multi-model.py)。定期実行の skill-eval ([README.md](README.md)) とは別に、手で回す。

| | skill-eval (定期実行) | multi-model (手動) |
|---|---|---|
| 問い | skill の有無で結果が良くなるか (Δ)・description で発火するか | 小さいモデルや別のエージェントでも skill どおりに最後まで進めるか・読ませる量は適切か |
| モデル | opus 1 つ (judge は sonnet) | claude haiku・codex の最小モデル・agy の最小 Gemini |
| 採点 | `evals/<case>/graders/` (llm と決定的の混在) | `evals/<case>/multi-model.json` の決定的な項目だけ |
| 直すもの | description | SKILL.md と参照の書き方、script の出力 |

強いモデルは skill が読みにくくても自分で補って通るので、skill の欠陥は小さいモデルで測らないと見えない。

## 課題と採点

課題は skill の eval をそのまま使う。依頼文は `prompt.md` の本文、題材は `place-files.sh`。同じフォルダに `multi-model.json` を置いた case だけが対象になる (`multi-model.py cases <skill>` で一覧)。

```json
{
  "minutes": 30,
  "gradleWrapper": "scripts/kotlin-tuple/check",
  "checks": [
    {"id": "setup-block", "type": "file_contains", "path": "build.gradle.kts", "pattern": ">>> kotlin-tuple"},
    {"id": "compiles", "type": "command", "run": ["./gradlew", "compileKotlin", "--console=plain"]}
  ]
}
```

| type | 見ること |
|---|---|
| `file_exists` / `file_absent` | `path` がある / 無い |
| `file_contains` / `file_not_contains` | `path` に正規表現 `pattern` がある / 無い (行頭・行末は行ごと。`(?s)` で改行をまたぐ) |
| `final_contains` / `final_not_contains` | 最後の返事 (`final.txt`) に `pattern` がある / 無い (大文字小文字は区別しない) |
| `glob_files` | `glob` に合うファイルの名前が `names` とちょうど同じ |
| `unchanged` | `paths` (正規表現) に合うファイルを変えていない |
| `only_changed` | 変えたファイルが全部 `paths` (正規表現) に合う |
| `command` | 題材のディレクトリで `run` が終了 0 (ビルドが通るか) |

- 点 = 通った項目の割合。llm の judge は使わない (長い trace の途中が judge に渡らず、誤って落ちることがある)
- `gradleWrapper`: 題材に Gradle wrapper を写す元。eval の `files/` に jar を持たない
- `afterCommit`: 題材を commit したあとに case のフォルダで走らせる script。利用者の未コミットの変更を残したい題材で使う (place-files.sh で作った変更は commit に入ってしまう)
- 題材にしか通らない直しを skill に入れない。題材だけの事情は題材の側を直す

## 回し方

作業場所はリポジトリの外 (既定 `/tmp/skill-eval-multi-model/`)。リポジトリの下だと、走らせたエージェントがこのリポジトリの CLAUDE.md や skill を拾う。

```sh
M=scripts/skill-eval/multi-model.py

# claude (クラウドでも): 作業場所を作り、subagent (model: haiku) に 1 行だけ渡し、終わったら採点する
python3 $M new kotlin-tuple generate-default-jvm-build --model haiku --effort default
#   → subagent への依頼: Read <作業場所>/TASK.md and do what it says.
python3 $M grade <作業場所> --calls <tool_uses> --seconds <duration_ms / 1000>

# codex・agy (Mac で。Remote Control 経由): CLI を 1 回走らせて採点まで
python3 $M run codex kotlin-tuple <case> --model <最小モデル> --effort medium --gradle-home /tmp/skill-eval-multi-model/gradle-home
python3 $M run agy kotlin-tuple <case> --model <最小 Gemini>-medium --effort medium --gradle-home /tmp/skill-eval-multi-model/gradle-home

# 基準と並べる (落ちた行があれば終了コード 1)
python3 $M table kotlin-tuple
```

- subagent には TASK.md の 1 行だけを渡す。前提やヒントを足すと測りたいものが変わる。TASK.md は「メッセージやスレッドに投稿しない」と書いてあるが、親のセッションの道具を持つ subagent が投稿してしまうことがある。投稿していないか見る
- クラウドの `claude -p` はログインが無く動かない。claude はクラウドでは subagent、Mac では `run claude`
- codex・agy は **1 本ずつ**。並べると利用枠の上限に達して起動に失敗する。Mac の分は早めに回し、結果をこまめに回収する。計測の間は `caffeinate -dimsu -t <秒>` でスリープを止める (ふたを閉じる・電源を抜くと効かない)
- agy に権限の引数が要るときは、機械の持ち主が決めて `SKILL_EVAL_AGY_FLAGS` (JSON の配列) で渡す。無制限の権限を勝手に足さない
- 動かせない道具は飛ばし、「測っていない」と書く
- クラウドのコンテナでは repo1.maven.org が 429 を返すことがある。`~/.gradle/init.d/` に Google のミラー (`https://maven-central.storage-download.googleapis.com/maven2/`) へ置き換える init script を置くと通る

## 見る数字と判定

| 数字 | 中身 | 落ちたとみなす線 |
|---|---|---|
| 点 | 通った項目の割合 | 基準より 0.1 を超えて低い |
| 読んだ skill | 開いた `.md` の合計 KB とページ数。skill の写しの atime を 2020 年に戻し、進んだものを数える | 基準の 1.3 倍を超える |
| grep | 同じ秒に 4 つ以上まとめて atime が進んだ `.md` (grep で触っただけ)。読んだ量とは分けて数える | 判定に使わない |
| 呼び出し・秒・入力トークン | 道具の呼び出し回数・時間・キャッシュ込みの入力トークン (`run` の回だけ) | 判定に使わない。1 本ではぶれが大きい |

- 1 本だけの失敗は偶然のことがある。落ちたらもう 1 本測り、2 本とも落ちたら直す
- 基準 (`.github/skill-eval/multi-model/<skill>.json`) は、直して良くなったときとモデルを替えたときだけ書き換える。毎回書き換えると少しずつの劣化を見逃す。`python3 $M baseline <skill>` が今の結果を同じ形で出す
- モデルは「そのとき各社でいちばん小さいもの」。替えたら報告に書く (数字が動いても skill のせいとは限らない)

## 落ちたときの直し方

1. `grade.json` の落ちた項目と、`trace.md` (subagent の回) か `log.jsonl` (`run` の回) を読み、原因を 1〜2 行にする。満点の回の trace も読む。2 本以上に出たつまずきを直す
2. 読む量を増やして直さない。ページを 1 枚にまとめる・script に任せる・script の出力に言わせる (小さいモデルは文章の注意を読み飛ばす)
3. 同じ行を測り直して `table` で確かめ、良くなったら基準を書き換えて同じ PR に入れる

## 出力

- `/tmp/skill-eval-multi-model/results.jsonl`: 1 本 = 1 行
- `/tmp/skill-eval-multi-model/runs/<id>/`: `project/` (作業した題材)・`final.txt`・`trace.md` か `log.jsonl`・`grade.json`・`reads.json`
