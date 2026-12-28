# setup: プロジェクトを始める・要る skill を入れる

`S=${CLAUDE_SKILL_DIR}/scripts/dev_app.py`。どのコマンドも `--project <git の root>` を付けて実行する (省略するとカレントディレクトリ)。

## 1. 状態を調べる

```bash
python3 "$S" inspect --project <root>
```

- `gh.ok` が false なら、`gh.fix` をユーザーに伝えて止まる (gh skill は gh 2.90 以降)
- `project.hasProject` が false なら新規、true なら既存プロジェクト。`project.platforms` は Gradle から見つけた target

## 2. platform を決める

```bash
python3 "$S" plan --project <root> --platforms <成果物の platform をカンマ区切り>
```

- `plan` の出力の `next` に従う。答えが要るのに聞けないとき (ユーザーが不在など) は、ここで `platforms` / `decline` / `install` を実行せずに、勧める platform と部品の一覧を見せて質問で終える
- 成果物の platform (android / ios) をユーザーに聞く。既存プロジェクトなら `project.platforms` を初期値にして確かめるだけにする
- `addPlatforms` に出た platform (desktop / web) は、**成果物が Android だけでも足すことを勧める**。`why` をそのまま理由として示し、足すかを聞く (推奨は足す)
- 決まったら記録する。断った platform は `decline` で記録し、verify で再び勧めないようにする

```bash
python3 "$S" platforms android,desktop,web --project <root>
python3 "$S" decline platform:web --project <root>     # 断ったときだけ
```

## 3. プロジェクトの雛形と target

`plan` を、決めた platform で取り直す。`gaps` と `missingTargets` を見る。

- `gaps` に `base-project` がある (新規): `instead` のとおり、ユーザーに公式の KMP wizard で雛形を作ってもらう。選んだ platform にチェックを入れるよう伝え、展開した場所が `<root>` になったら `git init` してから次へ進む
- `gaps` に `kmp-migration` がある (Android だけの KMP でないプロジェクトに desktop / web を足す): KMP 化は大きな変更なので、やるかをユーザーに確かめてから進める
- `missingTargets` (選んだのに Gradle に無い target) は、Kotlin 公式ドキュメントの手順で target を足す
- それ以外の `gaps` (skill がまだ無い要素) は、こういう穴があると 1 行ずつ伝えるだけにする

## 4. 入れる部品を決めて入れる

`plan` の `entries` を、`preselect` が true のもの (always / recommended のうち、このプロジェクトに当てはまるもの) を選んだ状態で一覧にして見せる。`kind` (skill / rule / library / code) ごとにまとめる。

- `on-demand` は「使う場面が来たら入れる」部品。一覧には出すが、ユーザーが望まなければ入れない
- `applicable` が false のものは、`notApplicableBecause` を添えて「今は入れない」側に置く
- 選んだものを入れる。選ばなかった always / recommended は `decline` で記録する (記録しないと verify で新しい部品として再び勧める)

```bash
python3 "$S" install --preselect --project <root>           # おすすめどおり (preselect が true の全部)
python3 "$S" install --preselect <足す ID...> --project <root>  # おすすめ + on-demand から選んだもの
python3 "$S" install <ID...> --project <root>               # 選んだものだけ
python3 "$S" decline <ID...> --project <root>
```

`--preselect` は記録した platform と断った部品を見て決めるので、`platforms` と `decline` を先に済ませる。

`install` は数分かかる (部品を全部入れると 3 分ほど)。Bash の timeout を 10 分にして、終わるまで待つ。途中で止めて入れ直さない。

`install` は skill を `gh skill install --agent claude-code --scope project` で `<root>/.claude/skills/` に、rule を `<root>/.claude/rules/` に入れる。入っているものは飛ばす。

library は、最新の安定版を `gradle/libs.versions.toml` に書き、module の `plugins { }` と source set ごとの `dependencies { }` に足す (一緒に要る library も先に入れる)。

- 終了コード 4 で「module の候補が 2 つ以上ある」と出たら、候補からアプリのコードがある module をユーザーと決め、`--module <:名前>` を付けて同じ `install` をやり直す
- 結果の `todo` (desugaring を有効にする・DataStore の置き場所を作るなど) は、ここで AI が行う。終わったら Gradle の sync / build が通るかを確かめる

code は、`assets/` の Kotlin のファイルをアプリの package に合わせて置く。

- 「アプリの package が分からない」と出たら、ユーザーに package を確かめ、`--package <com.example.app>` を付けて同じ `install` をやり直す
- `app-json` は、一緒に入れたライブラリ (Arrow など) の serializer を `AppSerializersModule` に登録するところまで行う。ライブラリをあとから足したときも `install` が登録する
- Konsist のテスト (`konsist`・`konsist-app-json`) は、katachi が作る `:architecture-test` に置く。その module がまだ無ければ `result` が `waiting` になる。これは失敗ではなく、5. の最後にやり直す
- katachi を断ったときは待たずに、Konsist だけの module `:konsist-test` を作って置く

## 5. 入れた skill の setup に引き継ぐ

`install` の出力の `next` の順に、各 skill を読んで、その skill の setup の手順があれば実行する。中身の判断はその skill の手順に従い、ここでは何も足さない。library と code の `next` は 4. の `todo` と build の確認で済んでいる。

- `next` の先頭に `katachi (CLI)` があれば、端末に katachi コマンドが無いか、古い。書いてあるコマンドをユーザーに実行してもらう (頼まれたら代わりに実行してよい)。待つあいだに、ほかの skill の setup を進める
- katachi の setup は、ほかの skill の setup が全部終わってから行う。先に行うと、あとの skill が置くファイルが katachi の違反になる
- `waiting` だった部品は、katachi の setup が終わったら `next` の最後のとおり `install` をやり直して置く。置いたテストを回し、落ちた所を AppJson に置き換える

- 入れたばかりの skill が見えないときは、Claude Code を開き直すようユーザーに伝える
- 最後に、入れたもの・断ったもの・残った穴 (`gaps`) を短くまとめ、`.claude/` と Gradle の変更をコミットするよう勧める
