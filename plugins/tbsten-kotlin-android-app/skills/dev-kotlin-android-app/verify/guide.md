# verify: 構成をチェックして追いつかせる

`S=${CLAUDE_SKILL_DIR}/scripts/dev_app.py`。どのコマンドも `--project <git の root>` を付けて実行する。
記録 (`.claude/dev-kotlin-android-app.json`) が無いプロジェクトなら、verify ではなく `setup/guide.md` に切り替える。

## 1. この skill 自身を最新にする

```bash
python3 "$S" verify --project <root>
```

- `selfUpdate` が true なら、先に `python3 "$S" update self --project <root>` を実行し、**更新後の skill で verify をやり直す** (新しい部品の一覧は skill 自身の更新で届く)
- `online` が false なら、`offlineReason` を伝え、更新の確認はできていないと明記したうえで残りを進める

## 2. 結果を見せて、やるものを選んでもらう

出力の項目ごとに 1 行で見せる。中身のある項目は、出力の `next` にやってよいことと聞くことが書いてある。ユーザーに聞けないときも、中身のある項目は最後の返事に全部書く。`actions` が 0 なら「最新です」とだけ伝えて終わる。

| 項目 | 意味 | 選ばれたら |
|---|---|---|
| `updates` | 入れた skill に新しい版がある (library の版は見ない。Renovate / Dependabot に任せる) | `update <ID...>` |
| `rulesChanged` | rule の本文が repo の最新と違う (手で直した可能性もある) | 差分の有無をユーザーに確かめてから `update <ID...>` (rule の `update` は repo の最新で上書きし、手で足した行は消える) |
| `renamed` | skill が改名された。旧名のまま入っている | `update <ID...>` で新名を入れ、`oldPath` を消してよいかユーザーに確かめてから消す |
| `oldPaths` | 新名の skill は入っていて、旧名のディレクトリが残っている | 消してよいかユーザーに確かめてから消す |
| `rulesUnchecked` | repo の最新を取得できず、rule の差分を確かめられていない | 確かめられていないと伝え、あとで verify をやり直す |
| `skillsUnchecked` | gh skill で入れたものでなく、最新かを確かめられない skill がある | そう伝え、`update <ID...>` で入れ直すかを聞く (手で直した所は消える) |
| `cli` | skill が使う端末のコマンド (katachi) が無い・古い・動かない | `fix` のコマンドをユーザーに実行してもらう (頼まれたら代わりに実行してよい) |
| `missing` | 入れたはずの部品が無い | `install <ID...>` |
| `waiting` | katachi の `:architecture-test` ができるのを待っている Konsist のテスト | katachi の setup を終えてから `install <ID...>`。katachi を使わないなら `decline katachi` のあとに `install <ID...>` |
| `serializersMissing` | あとから入れたライブラリの serializer が `AppSerializersModule` に無い | `install app-json` (足りない登録だけを足す) |
| `newEntries` | 前回の後に増えた部品 (always / recommended。library と code も含む) | `install <ID...>`、要らなければ `decline <ID...>`。library と code の入れ方は setup の「4. 入れる部品を決めて入れる」と同じ |
| `addPlatforms` | まだ無い開発用の platform | setup の「2. platform を決める」と同じく理由を示して聞く。断ったら `decline platform:<id>` |
| `gaps` | skill がまだ無い要素 | 伝えるだけ |

`update` / `install` は 1 件で 1 分ほどかかる。Bash の timeout を 10 分にして、終わるまで待つ。

## 3. 引き継ぐ

`update` / `install` の出力の `next` の順に、各 skill を読み、その skill に setup や「足りないものを調べる」手順があれば実行する (skill の更新で増えたものは、その skill の手順が拾う)。最後に変えたものをまとめ、`.claude/` の変更をコミットするよう勧める。

## 定期実行

`verify --fail-on-actions` は、やることがあると終了コード 3 で終わる。CI などで定期的に回すときは、この終了コードで「人か Agent が verify をする」合図にできる。
