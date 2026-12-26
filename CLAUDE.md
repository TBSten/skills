# CLAUDE.md

TBSten の Claude Code skills・rules コレクションリポジトリ。

## プロジェクト構成

```
.
├── README.md / README.ja.md    # スキル・ルール一覧 (HTML table 形式)
├── .claude-plugin/
│   ├── marketplace.json         # Claude Code plugin marketplace 定義 (生成物。手で編集しない)
│   └── icon.png                 # marketplace のアイコン (README 見出し用。plugin の UI には出ない)
├── skills/
│   ├── <skill-name>.md          # スキル詳細ドキュメント (英語)
│   ├── <skill-name>.ja.md       # スキル詳細ドキュメント (日本語)
│   └── <skill-name>/
│       ├── SKILL.md             # スキル本体 (frontmatter 付き)
│       ├── *.md                 # 参照ドキュメント
│       └── example/             # サンプルコード
├── rules/
│   ├── install.sh               # ルールインストールスクリプト
│   ├── install/                 # 短縮URL用 Cloudflare Worker (rules.tbsten.me/i)
│   ├── <rule-name>.md           # ルール詳細ドキュメント (英語)
│   ├── <rule-name>.ja.md        # ルール詳細ドキュメント (日本語)
│   └── <rule-name>/
│       ├── RULE.md              # ルール本体 (.claude/rules/<rule-name>.md として配置される)
│       └── **/*                 # 参照ファイル (カレントディレクトリに配置される)
└── prompts/
    ├── <prompt-name>.md         # プロンプト詳細ドキュメント (英語)
    ├── <prompt-name>.ja.md      # プロンプト詳細ドキュメント (日本語)
    └── <prompt-name>/
        └── PROMPT.md            # プロンプト本体 (raw URL 参照で一回限り実行される)
```

## Skills の構成ルール

- `skills/<skill-name>/SKILL.md` がスキルのエントリポイント
- SKILL.md には YAML frontmatter (`name`, `description`, `metadata.status`) を含める
- 参照ドキュメントやサンプルコードは同ディレクトリ内に配置
- `skills/<skill-name>.md` / `<skill-name>.ja.md` で詳細ドキュメントを用意
- インストール: `gh skill install tbsten/skills <skill-name>`
- skill の変更を main に取り込んだら、ローカルにインストール済みのコピー (`~/.claude/skills/<skill-name>`) があるか確認し、あれば同期する (再インストール or `scripts/` `assets/` `references/` の rsync)。リポジトリが SSoT で、同期を忘れると修正が実行時に効かない

## Rules の構成ルール

- `rules/<rule-name>/RULE.md` がルール本体
- RULE.md 以外のファイルは参照ファイルとしてユーザーのカレントディレクトリに配置される
- サブディレクトリのネストも可能 (再帰的にダウンロードされる)
- `rules/<rule-name>.md` / `<rule-name>.ja.md` で詳細ドキュメントを用意
- status は英語詳細ドキュメント `rules/<rule-name>.md` の frontmatter に記載 (RULE.md には書かない)
- インストール: `curl -fsSL https://rules.tbsten.me/i | bash -s -- <rule-name>`

## Prompts の構成ルール

- `prompts/<prompt-name>/PROMPT.md` がプロンプト本体。skill と違いインストール不要の一回限りのプロンプトで、README の実行プロンプトから raw URL (`https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/<prompt-name>/PROMPT.md`) を参照させて実行する
- PROMPT.md には frontmatter を付けない (raw URL で直接取得・実行されるため)
- 参照ファイルは prompts/ にコピーせず、既存 skill 等のファイルを raw.githubusercontent.com URL で参照する (多数の場合は sparse clone を案内)
- `prompts/<prompt-name>.md` / `<prompt-name>.ja.md` で詳細ドキュメントを用意
- status / group は英語詳細ドキュメント `prompts/<prompt-name>.md` の frontmatter に記載 (PROMPT.md には書かない)
- 追加・更新は `.claude/skills/contribute-prompt.md` スキルで行う (既存 skill のプロンプト化手順もそこに記載)

## Plugin marketplace

- リポジトリ自体が Claude Code plugin marketplace `tbsten-skills` を兼ねる (`/plugin marketplace add TBSten/skills` → `/plugin install <plugin>@tbsten-skills`)
- plugin は Group と 1 対 1 (contribute-* は `contribute` plugin)。どの plugin も `source: "./"` + `skills` 配列で `skills/<name>` を参照するだけで、ファイルの複製や plugin.json は持たない。`Archived` の skill は収録しない。rule / prompt は plugin の対象外
- `.claude-plugin/marketplace.json` は生成物。SSoT は SKILL.md の `metadata.group` / `metadata.status` と `scripts/marketplace/plugins.json` (グループ ↔ plugin 名の対応)。skill の追加・削除・group / status 変更のたびに `scripts/marketplace/generate.sh` を実行して差分をコミットする
- 新グループを追加したら `scripts/marketplace/plugins.json` に plugin を足し、README の「🧩 Plugin としてインストール」表にも行を足す
- plugin の `name` は ID で、`<plugin>@tbsten-skills` や `/<plugin>:<skill>` の接頭辞になる。`tbsten-<名前>` (例: `tbsten-kotlin-android-app`) にする。改名するときは旧 name を `renamedFrom` に足す (marketplace.json の `renames` になり、旧名で入れた人の設定が新名に移る。追記のみで消さない)
- UI に出る表示名は `displayName` で、`TBSten <英語グループ名>` (例: `TBSten Task Management`) にする。`generate.sh` が `tbsten-` / `TBSten ` で始まらないものを弾く
- CI `.github/workflows/marketplace-check.yml` が `generate.sh --check` と `claude plugin validate . --strict` で再生成漏れ・スキーマ違反を検出する

## Agent Plugins (Codex / Copilot など向け)

- 同じ plugin 分けを [Agent Plugins 1.0](https://agent-plugins.org/specification) 形式でも配る。置き場所は `agent-plugins` ブランチ (`plugins/<plugin>/plugin.json` + `plugins/<plugin>/skills/<skill>/`、Codex / Copilot CLI 用の `.claude-plugin/marketplace.json` は marketplace 名 `tbsten-agent-plugins`)
- 仕様では skill は plugin ルート直下の `skills/` からしか見つからず、ルート外を指す symlink も拒否される。そのため plugin ごとに skill をコピーする必要があり、main にはコミットしない
- 組み立ては `scripts/agent-plugins/build.sh <out-dir>` (入力は `.claude-plugin/marketplace.json`。version は plugin ごとに `1.0.<skill 群に触れたコミット数>`)。CI `.github/workflows/agent-plugins-publish.yml` が PR では組み立てと schema 検証だけ、main への push では `agent-plugins` ブランチに force push する。ブランチは手で編集しない
- plugin.json は閉じたスキーマ (`$schema` `name` `version` `description` `author` `homepage` `repository` `license` `keywords` `extensions` のみ)。`displayName` などは入れられない。schema のコピーは `scripts/agent-plugins/plugin.schema.json`
- skill の追加・group 変更で特別な作業は要らない (`generate.sh` を回せば次の main push で反映される)

## 命名

- skill / rule / prompt の名前と skill の中のパスで使う言葉は `.claude/rules/naming.md` に従う (例: `startup` `bootstrap` `starter` は `setup` に寄せ、skill 名には `setup` を入れず `dev-<対象>` + `<skill-dir>/setup/` にする)
- 言葉の辞書の SSoT は `scripts/naming-check/vocabulary.json`。検査は `scripts/naming-check/check.sh` (CI `.github/workflows/naming-check.yml` は PR で増えた違反だけを見る)。言葉の決まりは今後増やすので、言われたら辞書に足す

## AI 責務最小化

- 各 skill / rule / prompt は、実行時に AI が判断する範囲を最小限にする。決定的な作業 (scaffold・コピー・置換・コマンド列・検証) は script に寄せる
- 判断基準・種別ごとの script 同梱方法・PR 前チェックリストは `.claude/skills/contribute-{skill,rule,prompt}.md` の「AI 責務最小化 (script 化)」セクションを正とする

## 人間向けドキュメントの品質

- 対象は人間が読む README.md / README.ja.md と `skills|rules|prompts/<name>.md` / `.ja.md`。SKILL.md・RULE.md・PROMPT.md などの AI 向けファイルは対象外
- 日本語版が原本、英語版はその訳。書き方の決まり (原本と訳・文章の方針 🆖/🆗・人に直されたときの足し方) は `.claude/rules/docs-writing.md` を正とする
- 機械検査は `scripts/docs-check/check.sh` (日英の組と構成・リンク・同梱ファイルのパスのリンク化・README と SSoT の一致・言い換え辞書 `prh.yml`・である調・文の長さ)。CI `.github/workflows/docs-check.yml` が PR ごとに `--base` 付きで回す
- 機械では見ない内容の食い違い (詳細ドキュメントと SKILL.md・同梱ファイル) は `.claude/skills/review-docs.md` でレビューする

## library-watch (自動更新 PR)

- `.github/workflows/library-watch.yml` が約 2 週に 1 回 TBSten の Kotlin ライブラリの差分を調べ、関連 skill を更新する PR (ブランチ `library-watch/auto`) を作る
- 調べるライブラリの SSoT は `.github/library-watch/libraries.yml`。書き換えは `scripts/library-watch/update-state.sh` を使う。仕組み・必要な設定は `.github/library-watch/README.md`

## skill-eval (Improve / Benchmark の定期実行)

- `.github/workflows/skill-eval.yml` が約 2 週に 1 回 (library-watch と逆の週) skill を 3 件ずつ選び、Benchmark (`claude plugin eval` で skill あり / なしを比較) と Improve (skill-creator の `run_loop.py` で description を最適化) を回して PR (ブランチ `skill-eval/auto`) を作る
- skill を各社の小さいモデル (claude haiku・codex・agy) で測る手動の評価は `scripts/skill-eval/multi-model.py`。採点は `evals/<case>/multi-model.json` の決定的な項目、基準は `.github/skill-eval/multi-model/<name>.json`。手順は `.github/skill-eval/multi-model.md`
- eval は `skills/<name>/evals/` (`<case>/` と `trigger-eval.json`)。無い skill は初回に AI が作る。評価結果の推移の SSoT は `.github/skill-eval/history/<name>.jsonl`。仕組み・必要な設定は `.github/skill-eval/README.md`

## pr-conflict (PR のコンフリクト検知)

- `.github/workflows/pr-conflict.yml` が main への push と PR の作成・push のたびに open な PR を全部調べ、base とコンフリクトした PR の head に commit status `pr-conflict` (failure) を付ける。コンフリクトした PR では `pull_request` の CI が走らないので、この印が唯一の合図になる
- 自分の PR に `pr-conflict` の failure が付いたら、ユーザーに聞かずに直す。base を merge する (rebase・force push はしない) → コンフリクトを解消する → push → CI が通るまで見届ける。生成物 (`marketplace.json`・`catalog.json`) は手で混ぜず、base 側の版に戻してから `scripts/marketplace/generate.sh` で作り直す
- 判定は `scripts/pr-conflict/detect.sh` (GitHub の `mergeable` を使わず `git merge-tree` で試す)、印は `scripts/pr-conflict/set-status.sh`。変えたら `scripts/pr-conflict/check/run.sh` を通す (CI は `.github/workflows/pr-conflict-check.yml`)。仕組み・直し方・手動実行は `.github/pr-conflict/README.md`

## kotlin-style の PreviewRoot 一式

- `skills/kotlin-style/assets/preview-root/` (Kotlin の一式と `manifest.json`) は、`skills/kotlin-style/scripts/preview_root.py` がプロジェクトに置く。一式を手でコピーした写しを repo の他の場所に持たない (eval の fixture も `place-files.sh` から install script で置く)
- 一式・`preview_root.py`・`references/preview-root/*.md` のコードを変えたら、`scripts/kotlin-style/preview-root-check/` の Gradle プロジェクト (desktop + Android の UI テスト) と `scripts/kotlin-style/check-kit-style.sh` を通す。CI は `.github/workflows/kotlin-style-check.yml`。手順は `scripts/kotlin-style/preview-root-check/README.md`
- setup レポートの項目の SSoT は `skills/kotlin-style/assets/setup/items.json`。項目を足すときは、`setup_report.py` に detector、`references/setup/<id>.md` に入れ方、`references/setup/report.md` の表に 1 行を足す。入れ方に載せた設定は `scripts/kotlin-style/setup-check/` で実際にビルドして確かめる

## kotlin-tuple の Gradle script plugin

- 生成ロジックの SSoT は `skills/kotlin-tuple/assets/kotlin-tuple.gradle.kts`、golden は `skills/kotlin-tuple/example/`。どちらか・`scripts/setup.py` を変えたら `scripts/kotlin-tuple/check/run.sh` を通す (package `com.example.tuple`・N = 20 の生成物が example/ と 1 バイト一致するかも見る)。CI は `.github/workflows/kotlin-tuple-check.yml`

## kotlin-cartesian-product の Gradle script plugin

- `skills/kotlin-cartesian-product/assets/cartesian-product.gradle.kts` (生成ロジックの SSoT) と `scripts/setup.py` を変えたら、`scripts/kotlin-cartesian-product/check/run.sh` を通す。Kotlin/JVM・KMP (jvm)・kotlin-tuple 連携の 3 モジュールに setup.py をかけ、configuration cache 込みでテストする。CI は `.github/workflows/kotlin-cartesian-product-check.yml`
- kotlin-tuple の `assets/` `scripts/` を変えたときも同じ CI が回る (Tuple を返す overload が kotlin-tuple の生成物に依存するため)

## Status

各 skill / rule / prompt には成熟度を表す status を持たせる。

| status | 絵文字 | 意味 |
|---|---|---|
| `WIP` | 🌱 | 作成中だけど一旦出してみた |
| `Experimental` | 🧪 | 使えるはずだが、しっかり検証はされていない |
| `Active` | ✅ | プロダクションレディで実用的に使える |
| `Active-Prime` | 💎 | Active かつ定番として愛用している |
| `Archived` | ❌ | 役目を終えた・メンテナンスされていない |

- **SSoT**: skill は `SKILL.md` の `metadata.status`、rule / prompt はそれぞれ `rules/<name>.md` / `prompts/<name>.md` の frontmatter `status`
- README.md / README.ja.md の Status 列は SSoT のミラー (絵文字+ラベル表示)。必ず一致させる
- skill の status を変えたら `scripts/marketplace/generate.sh` で marketplace.json も再生成する (Archived は plugin から外れる)
- `Archived` の skill / rule / prompt は README の通常テーブルには載せず、🤝 Contribute セクション下の `<details>` (Archived 一覧) に移動する
- 新規追加時のデフォルトは `Experimental`
- status の変更は `.claude/skills/change-status.md` スキルで行う
- `as=<name>` オプションで保存名を変更可能

## Group

各 skill / rule / prompt には所属グループを持たせ、README の一覧テーブルはグループごとにまとめて表示する。

| 絵文字 | グループ (ja) | Group (en) |
|---|---|---|
| 🔴 | タスク管理 | Task Management |
| 🟢 | Kotlin / Android アプリ開発 | Kotlin / Android App Development |
| 🟣 | Kotlin ライブラリ/ツール開発 | Kotlin Library / Tool Development |
| 🔵 | Web フロントエンド | Web Frontend |
| ⚫️ | Git / GitHub | Git / GitHub |
| 🟡 | テスト・検証 | Testing / Verification |
| 🟠 | Agent / Skill 開発 | Agent / Skill Development |

- **SSoT**: skill は `SKILL.md` の `metadata.group`、rule / prompt はそれぞれ `rules/<name>.md` / `prompts/<name>.md` の frontmatter `group`。いずれも日本語グループ名で記載する (絵文字は付けない)
- README.md / README.ja.md の一覧テーブル先頭の Group / グループ列は SSoT のミラー (英語版は上表の英語名で表示)。必ず一致させる
- グループセルは各グループの **先頭行のみ** `絵文字 + 半角スペース + グループ名` (例: `🔴 タスク管理`) を記載し、同グループの 2 行目以降は空セル `<td></td>` にする
- テーブルの行は上表のグループ順に並べ、同じグループの行は隣接させる (行の追加は該当グループのまとまりの中に挿入する)
- 新規追加時は既存グループから選ぶ。適切なグループが無ければ上表に新グループを追加した上で使う
- 🤝 Contribute セクションの skill (contribute-skill / contribute-rule / contribute-prompt) はグループ対象外

## dev-kotlin-android-app の部品一覧

- `skills/dev-kotlin-android-app/assets/catalog.json` (勧める skill / rule の一覧) は生成物。SSoT は各 SKILL.md の `metadata.dev-kotlin-android-app` (`-requires`) と `rules/<name>.md` の同名の frontmatter。`scripts/marketplace/generate.sh` が `scripts/dev-kotlin-android-app/generate.py` も回す
- group が「Kotlin / Android アプリ開発」の skill / rule は値が必須 (勧めないなら `none`)。改名・削除は `assets/base.json` の `renames` / `removed` に足す。漏れは generate.py と CI (marketplace-check) が弾く
- `scripts/` を変えたら `scripts/dev-kotlin-android-app/check/run.sh --online` を通す。CI は `.github/workflows/dev-kotlin-android-app-check.yml`

## kotlin-error-handling の script

- `skills/kotlin-error-handling/` の `assets/kotlin/`・`scripts/`・`references/conventions.md` を変えたら `scripts/kotlin-error-handling/check/run.sh` を通す (setup.py で置いた基盤のビルド・fix-abnormal-cases の例のテスト・check.py の fixture)。CI は `.github/workflows/kotlin-error-handling-check.yml`
- setup が入れる rule (`.claude/rules/kotlin-error-handling.md`) の本文の SSoT は `references/conventions.md`。旧 rule `rules/kmp-error-handling/` は Archived で、直さない

## kotlin-domain-model の script と KSP processor

- `skills/kotlin-domain-model/` の `assets/`・`scripts/`・`references/conventions.md` を変えたら `scripts/kotlin-domain-model/check/run.sh` を通す (setup.py で置いた基盤と KSP processor のビルド・生成された Arb のテスト・scaffold_samples.py の出力と `expected/` の一致・check / inventory / move_model)。CI は `.github/workflows/kotlin-domain-model-check.yml`
- Arb を持つ型の一覧は KSP processor の `Builtins` (`assets/ksp/.../ArbTypes.kt`) と `scripts/scaffold_samples.py` の `BUILTINS` の 2 か所にある。足すときは両方に足し、`check/domain/model/.../coverage/Coverage.kt` にもプロパティを足す
