---
paths:
  - "skills/**"
  - "rules/**"
  - "prompts/**"
  - ".claude/skills/contribute-*.md"
---

# skill・rule・prompt の命名

skill / rule / prompt の名前と、skill の中のディレクトリ名・ファイル名で使う言葉をそろえる。
同じ意味の言葉が名前ごとに違う (`setup` / `bootup` / `starter` …) と、利用者は一覧から探せず、AI も skill を呼び分けにくい。

## 言葉の辞書

辞書の SSoT は `scripts/naming-check/vocabulary.json`。今の中身は `scripts/naming-check/check.sh --list` で表に出る。

- **見出し語 (`canonical`)** だけを使い、**使わない言葉 (`synonyms`)** は名前に入れない
  - 🆖 `kotlin-library-bootup` `react-vite-supabase-starter` `exploratory-pr-verification`
  - 🆗 `setup` `verify` に寄せる
- **`skill_name`** は skill 名での扱い
  - `avoid` — skill 名に入れない (`setup`)
  - `prefix` — skill 名に入れるなら先頭だけ (`verify-<対象>`)
  - `any` — どこでもよい
- 辞書は skill / rule / prompt の名前、skill の中のパスに当てる。`example/` `evals/` `assets/` の中は利用者のプロジェクトの写しなので当てない

## skill は「対象」で 1 つにし、作業は中のディレクトリに分ける

始める・検証するといった作業の種類で skill を分けず、対象ごとに `dev-<対象>` の skill を 1 つ作る。
作業の種類はその中のディレクトリ (`<skill-dir>/setup/`・`<skill-dir>/verify/` など) に置く。
同じ対象の skill が作業ごとに増えると、description が似通って呼び分けられなくなり、共通の知識も skill 間で重複する。

- 🆖 `setup-react` (始める作業だけの skill)
- 🆗 `dev-react` にして、始める手順は `skills/dev-react/setup/` に置く
- 🆖 `intellij-plugin-dev` (`dev` を後ろに付ける)
- 🆗 `dev-intellij-plugin`。`dev` は辞書で「先頭だけ」にしてあり、`<対象>-dev` は検査で弾かれる
- 🆖 `react-verify`
- 🆗 まず `skills/dev-react/verify/` に置けないかを考える。対象をまたいで使う検証なら、独立した `verify-<対象>` の skill にする

prompt は一回限りの手順書なので、名前に `setup` を入れてよい (`kotlin-compiler-plugin-setup` など)。使わない言葉 (`starter` など) は prompt でも使わない。

## 名前を付ける・変えるとき

新しい名前は、付ける前に script で確かめる。script を読解・書き換えせず、そのまま実行する:

```bash
scripts/naming-check/check.sh --name <skill 名の候補>   # 1 つの候補を確かめる
scripts/naming-check/check.sh --base origin/main         # PR 前。増えた違反だけを出す (CI も同じ)
scripts/naming-check/check.sh                            # 既にある名前も含めて全部出す
```

- 既にある名前の違反は、`--base` では出ない。名前を変えるのは install 名・plugin・README・詳細ドキュメントに響くので、ユーザーに確かめてから 1 skill ずつ行う
- skill の改名では `scripts/marketplace/generate.sh` を回す (plugin の中身が変わる)。詳細は `.claude/skills/contribute-skill.md`

## 言葉を足す

言葉の決まりは今後増える。ユーザーに「この言葉はこっちに寄せる」と言われたら、その場で次を行う:

1. `scripts/naming-check/vocabulary.json` の `words` に 1 項目を足す (見出し語が既にあれば `synonyms` に足す)。`hint` には「どう直すか」を書く
2. skill 名での扱い (`skill_name`) や、上の「対象で 1 つにする」のような判断の要る決まりがあれば、このファイルに原則・理由・🆖/🆗 の例を足す
3. `python3 scripts/naming-check/test_naming_check.py` と `scripts/naming-check/check.sh` を回し、既にある名前で新たに引っかかったものをユーザーに伝える (直すかはユーザーが決める)
