---
name: contribute-rule
description: >
  このリポジトリ (tbsten/skills) に新しい Claude Code rule を追加、または既存 rule を更新するためのスキル。
  rule のディレクトリ構成、RULE.md の作成、参照ファイルの配置、README テーブルの更新までを一貫して行う。
  rule は rules/install.sh 経由でユーザーの .claude/rules/ にインストールされる。
  このスキルはリポジトリのコントリビューター向けであり、ルールの利用者向けではない。
  Use when requested: "ルールを追加", "rule を追加", "新しいルールを作る", "add rule",
  "ルールを更新", "update rule", "ルールの修正", "ルールの内容を変更".
---

# contribute-rule: Rule の追加・更新

このリポジトリに新しい rule を追加、または既存 rule を更新する。

## Rule の構成

```
rules/<rule-name>/
├── RULE.md               # ルール本体 (必須。.claude/rules/<rule-name>.md として配置される)
└── **/*                   # 参照ファイル (任意。ユーザーのカレントディレクトリに配置される)
```

詳細ドキュメントは `rules/` ディレクトリ直下に配置:
- `rules/<rule-name>.md` — ルール詳細ドキュメント (英語)
- `rules/<rule-name>.ja.md` — ルール詳細ドキュメント (日本語)

## インストールの仕組み

`rules/install.sh` が以下を行う:
1. `rules/<rule-name>/RULE.md` → ユーザーの `.claude/rules/<rule-name>.md` にコピー
2. `rules/<rule-name>/` 内の RULE.md 以外のファイル → ユーザーのカレントディレクトリに再帰的にコピー
3. `as=<name>` オプションで保存名を変更可能

この仕組みを理解した上でファイルを配置すること。

## AI 責務最小化 (script 化)

skill / rule / prompt は、実行時に AI Agent が実装・作業・判断する範囲を最小限にする。
決定的な作業は事前に用意した script に寄せ、AI には判断が必要な部分だけを残す。
(このセクションの共通部分は contribute-skill.md / contribute-rule.md / contribute-prompt.md で同期して更新する)

### 判断基準

| script に寄せる (決定的な作業) | AI に残す (判断が必要な作業) |
|---|---|
| scaffold・テンプレート展開 | プロジェクト状況の把握と設計判断 |
| ファイルのコピー・リネーム・配置 | script に渡す入力値 (名前・パス・オプション) の決定 |
| sed 等による一括置換 | ユーザーへの確認・提案 |
| 順序が決まっているコマンド列 | script が失敗した時の原因分析と対処 |
| 成果物の検証 (ファイル存在・フォーマット・整合性チェック) | 検証 NG 時の修正内容の判断 |

「入力が同じなら結果が一意に決まる手順」を prose で AI に指示している箇所は、script 化の対象。
逆に、状況依存の判断まで script に押し込んで柔軟性を失わせない。

### script の同梱と参照 (rule)

- script は参照ファイルとして `rules/<rule-name>/` 配下に置く。install.sh が RULE.md 以外を**相対パスのままユーザーのカレントディレクトリにコピー**するため、`rules/<rule-name>/tools/<rule-name>/<script>` のようにユーザープロジェクトを汚しにくいパスで設計する
- install.sh は `curl -o` で保存するだけで**実行権限を付けない**。RULE.md 内の実行例は必ず `bash tools/<rule-name>/<script>.sh` / `node tools/<rule-name>/<script>.mjs` のようにインタープリタ明示で書く (`./<script>` 形式は動かない)
- RULE.md からはユーザーのプロジェクトルート基準の相対パスで参照し、「script を読解・書き換え・再実装せず、そのまま実行する」と明記する
- 既存例 (skill 側だが同じ思想): `skills/status-board/`

### script の品質要件

- bash は `set -euo pipefail` で始める
- 引数・前提条件を冒頭で検証し、失敗時は「何が・なぜ・どう直すか」が分かるエラーメッセージを stderr に出して非 0 で終了する
- 成功時の出力は AI が判定しやすい形式にする (要点のみ。可能なら `OK` 行や JSON)
- 冪等にする (再実行しても壊れない)。破壊的操作は明示フラグを必須にする

### PR 前セルフレビュー: AI 責務最小化チェックリスト

PR 作成前に以下を確認する:

- [ ] 決定的な手順 (scaffold / コピー / 置換 / 決まったコマンド列 / 検証) が prose で AI に委ねられていないか。該当があれば script 化したか
- [ ] script 化した作業の手順が本文 (SKILL.md / RULE.md / PROMPT.md) に重複記述されていないか (script を SSoT とする)
- [ ] 本文に「script を読解・書き換え・再実装せず、そのまま実行する」旨を明記したか
- [ ] script は失敗時に「何が・なぜ・どう直すか」が分かるエラーメッセージを出して非 0 終了するか
- [ ] script は冪等か。破壊的操作は明示フラグ必須になっているか
- [ ] script の入力 (引数・環境変数) が本文で定義され、AI の仕事が「入力値の決定」だけになっているか
- [ ] AI に残した作業は本当に判断が必要か (状況把握 / 設計判断 / ユーザー確認 / エラー分析のいずれかに該当するか)
- [ ] 逆に、判断が必要な部分まで script に押し込んで柔軟性を失っていないか
- [ ] script の参照パスが配布形態に合っているか (skill: `${CLAUDE_SKILL_DIR}/scripts/`、rule: カレント展開後の相対パス + インタープリタ明示、prompt: raw URL 取得)
- [ ] 検証も script 化されているか。AI の目視確認だけに頼っていないか

## 新規追加の手順

### Step 1: ユーザーへの確認

以下を確認する。ユーザーの指示から明確に読み取れる項目は確認を省略してよい。

1. **rule 名** — kebab-case。`rules/<rule-name>/` のディレクトリ名として使用。使う言葉は `.claude/rules/naming.md` に従い、`scripts/naming-check/check.sh --base origin/main` を通す
2. **ルールの内容** — Claude Code にどのような振る舞いを指示するルールか
3. **参照ファイルの有無** — ルールが参照するテンプレートやサンプルコード等があるか。ある場合、インストール時にユーザーのカレントディレクトリに配置されることを考慮してパスを設計する
4. **グループ** — どのグループに属する rule か。「group (必須)」セクションの表から選ぶ

### Step 2: ディレクトリとファイルの作成

1. `rules/<rule-name>/` ディレクトリを作成
2. `rules/<rule-name>/RULE.md` を作成
   - skill と異なり YAML frontmatter は不要。ルールの内容をそのまま記述する
   - ルールは命令形 (imperative) で記述する
3. 参照ファイルがあれば同ディレクトリに配置
   - サブディレクトリのネストも可能 (install.sh が再帰的にダウンロードする)
   - ファイルパスはユーザーのプロジェクトルートからの相対パスになることを意識する

### Step 2.5: 詳細ドキュメントの作成

`rules/` ディレクトリ直下に以下を作成:
- `rules/<rule-name>.md` (英語) — ルールの概要、適用対象、インストール方法、含まれるファイルの説明
- `rules/<rule-name>.ja.md` (日本語) — 上記の日本語版

書き方は `.claude/rules/docs-writing.md` に従う。日本語版を先に書き、英語版はそれを訳す (節の構成・コードブロックは日英で 1 対 1)。H1 の直後に相手の言語へのリンク (`[English](./<name>.md)` / `[日本語](./<name>.ja.md)`) を置く。

#### status (必須)

rule の成熟度は **英語詳細ドキュメント `rules/<rule-name>.md` の先頭 frontmatter** に記載する
(RULE.md はユーザーの `.claude/rules/` にそのまま配置されるため frontmatter を持たせない)。
`.ja.md` には付けず、英語版を SSoT とする。

```yaml
---
status: Experimental
group: <グループ名>
---
# <rule-name> Rule
```

値は以下の 4 つのいずれか:

| status | 絵文字 | 意味 |
|---|---|---|
| `WIP` | 🌱 | 作成中だけど一旦出してみた |
| `Experimental` | 🧪 | 使えるはずだが、しっかり検証はされていない |
| `Active` | ✅ | プロダクションレディで実用的に使える |
| `Active-Prime` | 💎 | Active かつ定番として愛用している |

新規追加時のデフォルトは `Experimental` (ユーザーの指示があればそれに従う)。
既存 rule の status を後から変更する場合は `change-status` スキルを使う。

#### group (必須)

rule の所属グループも status と同じく **英語詳細ドキュメント `rules/<rule-name>.md` の frontmatter** に、
**日本語グループ名** で記載する (`.ja.md` には付けず、英語版を SSoT とする。絵文字は付けない)。値は以下のいずれか:

| 絵文字 | グループ (ja) | Group (en) |
|---|---|---|
| 🔴 | タスク管理 | Task Management |
| 🟢 | Kotlin / Android アプリ開発 | Kotlin / Android App Development |
| 🟣 | Kotlin ライブラリ/ツール開発 | Kotlin Library / Tool Development |
| 🔵 | Web フロントエンド | Web Frontend |
| ⚫️ | Git / GitHub | Git / GitHub |
| 🟡 | テスト・検証 | Testing / Verification |
| 🟠 | Agent / Skill 開発 | Agent / Skill Development |

適切なグループが無い場合は、CLAUDE.md の Group 表とこの表に新グループを追加した上で使う。

#### dev-kotlin-android-app (group が「Kotlin / Android アプリ開発」なら必須)

`dev-kotlin-android-app` skill が Android アプリのプロジェクトに勧めるかを、`rules/<rule-name>.md` の frontmatter に書く (書き方と値の意味は `.claude/skills/contribute-skill.md` の同名の節)。

```yaml
dev-kotlin-android-app: recommended   # always | recommended | on-demand | none
dev-kotlin-android-app-requires: kmp  # 前提 (kmp / compose)。無ければ省略
```

書いたら `scripts/marketplace/generate.sh` を回し、`skills/dev-kotlin-android-app/assets/catalog.json` の差分をコミットに含める。

### Step 3: README の更新

`README.md` と `README.ja.md` の **Available Rules** テーブルに行を追加する。
既存の行のフォーマットに厳密に合わせること。テーブルは先頭に **Group** (日本語版は **グループ**) 列があり、
Install と Description の間に **Status** (日本語版は **ステータス**) 列がある。

- **行の挿入位置**: テーブルの行はグループごとにまとまっている。新しい行はテーブル末尾ではなく、
  同じグループの既存行のまとまりの末尾に挿入する (そのグループの行がまだ無ければ「group (必須)」の表の順に従った位置に挿入する)
- **グループセル**: グループの **先頭行のみ** `<td><絵文字> <グループ名></td>` (例: `<td>🟢 Kotlin / Android アプリ開発</td>`、英語版 README では表の英語名) を記載し、
  同グループの 2 行目以降は空セル `<td></td>` にする。グループ名は詳細ドキュメントの `group` frontmatter と必ず一致させる
- **ステータスセル**: `絵文字 + 半角スペース + status ラベル` で記載する (例: `🧪 Experimental`, `✅ Active`)。
  詳細ドキュメントの `status` frontmatter と必ず一致させる
- **説明セル**: **最大 80 文字**。詳細は詳細ドキュメント (`rules/<rule-name>.md` / `.ja.md`) に書き、README には要点のみを記載する

**README.md テンプレート** (グループ先頭行になる場合は 1 つ目の `<td></td>` を `<td><絵文字> <Group in English></td>` にする):
````html
<tr>
<td></td>
<td><a href="./rules/<rule-name>.md"><rule-name></a></td>
<td>

```sh
curl -fsSL https://rules.tbsten.me/i | bash -s -- <rule-name>
```

</td>
<td>🧪 Experimental</td>
<td>Description in English</td>
</tr>
````

**README.ja.md テンプレート** (グループ先頭行になる場合は 1 つ目の `<td></td>` を `<td><絵文字> <日本語グループ名></td>` にする):
````html
<tr>
<td></td>
<td><a href="./rules/<rule-name>.ja.md"><rule-name></a></td>
<td>

```sh
curl -fsSL https://rules.tbsten.me/i | bash -s -- <rule-name>
```

</td>
<td>🧪 Experimental</td>
<td>日本語の説明</td>
</tr>
````

### Step 4: ドキュメントの検査

人間向けドキュメント (README と詳細ドキュメント) の機械検査を通す。script をそのまま実行する:

```bash
scripts/docs-check/check.sh --base origin/main
```

- `OK docs-check` が出れば成功。CI (`.github/workflows/docs-check.yml`) も同じものを回す
- 言い換え辞書 (`scripts/docs-check/prh.yml`) の指摘は `--fix` で直る。それ以外は ERROR の `fix:` に従って直す
- 日本語版だけ・英語版だけを変えたと言われたら、もう一方にも同じ変更を入れる (表記だけの修正なら、コミットメッセージに `Docs-Translation-Not-Needed: <パス>` の行を入れる)
- 内容が実体と合っているか・文章の方針に沿っているかは機械では見ない。気になるときは `.claude/skills/review-docs.md` でレビューする

## 既存ルールの更新

1. `rules/<rule-name>/RULE.md` を編集する
2. 参照ファイルの追加・削除・変更も同ディレクトリ内で行う
3. `rules/<rule-name>.md` / `<rule-name>.ja.md` の説明も必要に応じて同期する
4. `rules/install.sh` は全ルール共通のスクリプトなので、個別ルールの更新では変更不要
5. ユーザーは同じインストールコマンドを再実行すれば最新版に更新される
6. Step 4 の `scripts/docs-check/check.sh --base origin/main` を通す

## 注意点

- rule は Claude Code plugin marketplace (`.claude-plugin/marketplace.json`) には載らない (plugin が扱えるのは skill 等のみ)。rule の追加・更新で marketplace の再生成は不要。ただし新しいグループを作った場合は、そのグループの skill が入る plugin を `scripts/marketplace/plugins.json` に追加しておく (contribute-skill.md の Step 6)
- `<rule-name>.md` (英語) と `<rule-name>.ja.md` (日本語) は **常に同期して更新** する。日本語版が原本で、書き方は `.claude/rules/docs-writing.md`。PR 前に `scripts/docs-check/check.sh` を通す
- テーブルは HTML `<table>` タグで記述し、Install 列のコマンドは ```sh code block で記載する
- 参照ファイルのパス設計時は、ユーザーのプロジェクトルートに展開されることを考慮する
- status は `rules/<rule-name>.md` の frontmatter を SSoT とし、README のステータス列と必ず一致させる (RULE.md には書かない)
- group も `rules/<rule-name>.md` の frontmatter (日本語グループ名) を SSoT とし、README のグループ列 (英語版は英語名) と必ず一致させる (RULE.md には書かない)。グループセルの記載はグループ先頭行のみ (絵文字付き)、継続行は空セル
- README の説明列は最大 80 文字。収まらない詳細は詳細ドキュメント側に書く
- 決定的な手順は prose で書かず script 化する。「AI 責務最小化 (script 化)」セクションのチェックリストを PR 前に実施する
