# Skills

<img src="./.claude-plugin/icon.png" alt="tbsten-skills" width="160" align="right">


[English](./README.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

TBSten の [Claude Code](https://docs.anthropic.com/en/docs/claude-code) 向けのスキル・ルール・プロンプト集。
Kotlin / Android アプリ、Kotlin ライブラリ、Web フロントエンド、Git / GitHub、テスト・検証などの作業を AI に任せやすくする。

## 🚀 使い方

使いたいものを下の一覧から選び、種類に合った方法で入れる。名前のリンク先に、頼み方の例と何が起きるかを書いている。

| 種類 | 何か | 入れ方 |
|---|---|---|
| skill | 頼んだときに AI が使う手順と script | 一覧の `gh skill install` を実行する。グループごとの plugin でまとめて入れてもよい |
| rule | `.claude/rules/` に入り、頼まなくても自動で効く規約 | 一覧の `curl` を実行する |
| prompt | 何も入れずに 1 回だけ実行する指示書 | 一覧の「実行」列の文を Claude Code に貼り付ける |

> **ステータス:** 🌱 WIP ・ 🧪 Experimental ・ ✅ Active ・ 💎 Active-Prime ・ ❌ Archived

## 🧩 Plugin としてインストール

plugin はグループごとに 1 つあり、入れるとそのグループの skill (Archived 以外) がすべて入る。
skill は `<plugin>:<skill>` の名前 (例: `/tbsten-kotlin-android-app:kotlin-style`) で呼べる。ルール・プロンプトは plugin に含まれない。

<table>
<tr>
<th>グループ</th>
<th>Plugin</th>
<th>インストール</th>
</tr>
<tr>
<td>🔴 タスク管理</td>
<td><code>tbsten-task-management</code></td>
<td>

```sh
/plugin install tbsten-task-management --marketplace TBSten/skills
```

</td>
</tr>
<tr>
<td>🟢 Kotlin / Android アプリ開発</td>
<td><code>tbsten-kotlin-android-app</code></td>
<td>

```sh
/plugin install tbsten-kotlin-android-app --marketplace TBSten/skills
```

</td>
</tr>
<tr>
<td>🟣 Kotlin ライブラリ/ツール開発</td>
<td><code>tbsten-kotlin-library-dev</code></td>
<td>

```sh
/plugin install tbsten-kotlin-library-dev --marketplace TBSten/skills
```

</td>
</tr>
<tr>
<td>🔵 Web フロントエンド</td>
<td><code>tbsten-web-frontend</code></td>
<td>

```sh
/plugin install tbsten-web-frontend --marketplace TBSten/skills
```

</td>
</tr>
<tr>
<td>⚫️ Git / GitHub</td>
<td><code>tbsten-git-github</code></td>
<td>

```sh
/plugin install tbsten-git-github --marketplace TBSten/skills
```

</td>
</tr>
<tr>
<td>🟡 テスト・検証</td>
<td><code>tbsten-testing-verification</code></td>
<td>

```sh
/plugin install tbsten-testing-verification --marketplace TBSten/skills
```

</td>
</tr>
<tr>
<td>🟠 Agent / Skill 開発</td>
<td><code>tbsten-agent-skill-dev</code></td>
<td>

```sh
/plugin install tbsten-agent-skill-dev --marketplace TBSten/skills
```

</td>
</tr>
<tr>
<td>🤝 コントリビュート用スキル</td>
<td><code>tbsten-contribute</code></td>
<td>

```sh
/plugin install tbsten-contribute --marketplace TBSten/skills
```

</td>
</tr>
</table>

表の 1 行で marketplace の追加とインストールを同時に行うには、Claude Code 2.1.275 以降が要る。それより前の版では次の 2 行で行う。

```sh
/plugin marketplace add TBSten/skills
/plugin install tbsten-kotlin-library-dev@tbsten-skills
```

`tbsten-` の付かない旧名で入れた plugin は、`/plugin marketplace update tbsten-skills` を実行すると新しい名前に引き継がれる。

<details><summary>Claude Code 以外のエージェントで使う</summary>
<p>

同じ plugin を [Agent Plugins 1.0](https://agent-plugins.org/specification) 形式でも配っている。Agent Plugins は、Codex や GitHub Copilot などのエージェントが共通で読める plugin の形式である。

`agent-plugins` ブランチの `plugins/<plugin>/` が 1 つの plugin で、中身は上の表と同じである。marketplace 名は `tbsten-agent-plugins` である。

```sh
# Codex
codex plugin marketplace add TBSten/skills --ref agent-plugins
codex plugin add tbsten-kotlin-library-dev@tbsten-agent-plugins

# GitHub Copilot CLI
copilot plugin marketplace add 'TBSten/skills#agent-plugins'
copilot plugin install tbsten-kotlin-library-dev@tbsten-agent-plugins
```

ほかのエージェント (VS Code、Cursor、Kiro など) では、そのエージェントの plugin のインストール方法で `plugins/<plugin>/` を指定する。これらのエージェントでの動作は確かめていない。

</p>
</details>

## ⭐️ 利用可能なスキル

<table>
<tr>
<th>グループ</th>
<th>スキル</th>
<th>インストール</th>
<th>ステータス</th>
<th>説明</th>
</tr>
<tr>
<td>🔴 タスク管理</td>
<td><a href="./skills/local-ticket-system.ja.md">local-ticket-system</a></td>
<td>

```sh
gh skill install tbsten/skills local-ticket-system
```

</td>
<td>✅ Active</td>
<td>Markdown ベースのローカルチケット管理システム（task / bug / chapter 対応）</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/status-board.ja.md">status-board</a></td>
<td>

```sh
gh skill install tbsten/skills status-board
```

</td>
<td>🧪 Experimental</td>
<td>作業状態 (PR / issue / ローカルブランチ / 未決事項) を依存グラフ + カンバンの 1 枚 HTML に集約</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/pm.ja.md">pm</a></td>
<td>

```sh
gh skill install tbsten/skills pm
```

</td>
<td>🧪 Experimental</td>
<td>PM の困りごとを診断して助言し、判断に効く資料 (憲章・WBS・リスク・ADR 等 46 種) だけ作る</td>
</tr>
<tr>
<td>🟢 Kotlin / Android アプリ開発</td>
<td><a href="./skills/dev-kotlin-android-app.ja.md">dev-kotlin-android-app</a></td>
<td>

```sh
gh skill install tbsten/skills dev-kotlin-android-app
```

</td>
<td>🧪 Experimental</td>
<td>Android を含む KMP プロジェクトを始め、要る skill とライブラリを入れて構成を最新に保つ</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/kotlin-tuple.ja.md">kotlin-tuple</a></td>
<td>

```sh
gh skill install tbsten/skills kotlin-tuple
```

</td>
<td>🧪 Experimental</td>
<td>Kotlin/KMP 向け型安全な Tuple ユーティリティを生成する Gradle 設定</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/kotlin-cartesian-product.ja.md">kotlin-cartesian-product</a></td>
<td>

```sh
gh skill install tbsten/skills kotlin-cartesian-product
```

</td>
<td>🧪 Experimental</td>
<td>Kotlin/KMP で型安全な cartesianProduct (直積) を使えるようにする Gradle 生成の設定</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/simple-loader.ja.md">simple-loader</a></td>
<td>

```sh
gh skill install tbsten/skills simple-loader
```

</td>
<td>🧪 Experimental</td>
<td>Kotlin/Compose Multiplatform 向け sealed interface ベースの非同期データ読み込み状態管理</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/navigation3-main-tab.ja.md">navigation3-main-tab</a></td>
<td>

```sh
gh skill install tbsten/skills navigation3-main-tab
```

</td>
<td>🧪 Experimental</td>
<td>Navigation 3 の SceneStrategy を活用した下タブ管理パターン (KMP + Compose)</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/dev-kmp-snapshot-testing.ja.md">dev-kmp-snapshot-testing</a></td>
<td>

```sh
gh skill install tbsten/skills dev-kmp-snapshot-testing
```

</td>
<td>🧪 Experimental</td>
<td>KMP + Compose プロジェクト向けスナップショットテスト基盤</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/kotlin-error-handling.ja.md">kotlin-error-handling</a></td>
<td>

```sh
gh skill install tbsten/skills kotlin-error-handling
```

</td>
<td>🧪 Experimental</td>
<td>異常系の洗い出しとハンドリング改修・基盤と rule の setup・規約レビュー (Kotlin)</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/kotlin-domain-model.ja.md">kotlin-domain-model</a></td>
<td>

```sh
gh skill install tbsten/skills kotlin-domain-model
```

</td>
<td>🧪 Experimental</td>
<td>domain model を :domain:model に集め、テストと Preview 用の Samples と Arb を用意する</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/kotlin-style.ja.md">kotlin-style</a></td>
<td>

```sh
gh skill install tbsten/skills kotlin-style
```

</td>
<td>🌱 WIP</td>
<td>てべすてん流 Kotlin スタイル (as・!!・require 禁止など) でレビューし、PreviewRoot など足りないものを setup する</td>
</tr>
<tr>
<td>🟣 Kotlin ライブラリ/ツール開発</td>
<td><a href="./skills/kotlin-compiler-plugin.ja.md">kotlin-compiler-plugin</a></td>
<td>

```sh
gh skill install tbsten/skills kotlin-compiler-plugin
```

</td>
<td>🧪 Experimental</td>
<td>Kotlin compiler plugin の新規作成・開発・レビュー・Kotlin 版対応・モジュール横断収集</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/kotlin-maven-central-publish.ja.md">kotlin-maven-central-publish</a></td>
<td>

```sh
gh skill install tbsten/skills kotlin-maven-central-publish
```

</td>
<td>✅ Active</td>
<td>Kotlin/KMP 向け Maven Central 公開設定</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/intellij-plugin-dev.ja.md">intellij-plugin-dev</a></td>
<td>

```sh
gh skill install tbsten/skills intellij-plugin-dev
```

</td>
<td>🌱 WIP</td>
<td>IntelliJ / Android Studio プラグインをエージェント主導で開発するためのツーリング・検証リファレンス</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/dev-kotlin-library.ja.md">dev-kotlin-library</a></td>
<td>

```sh
gh skill install tbsten/skills dev-kotlin-library
```

</td>
<td>🧪 Experimental</td>
<td>CI・publish・docs 付きの Kotlin/KMP ライブラリを一式立ち上げる</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/dev-ksp-plugin.ja.md">dev-ksp-plugin</a></td>
<td>

```sh
gh skill install tbsten/skills dev-ksp-plugin
```

</td>
<td>🧪 Experimental</td>
<td>KSP プラグインを 3 モジュール構成でスキャフォールド</td>
</tr>
<tr>
<td>🔵 Web フロントエンド</td>
<td><a href="./skills/dev-react-vite-supabase.ja.md">dev-react-vite-supabase</a></td>
<td>

```sh
gh skill install tbsten/skills dev-react-vite-supabase
```

</td>
<td>🧪 Experimental</td>
<td>React + Vite + Tailwind v4 + shadcn/ui + TanStack + Supabase の Web アプリプロジェクト作成</td>
</tr>
<tr>
<td>⚫️ Git / GitHub</td>
<td><a href="./skills/verify-exploratory-pr.ja.md">verify-exploratory-pr</a></td>
<td>

```sh
gh skill install tbsten/skills verify-exploratory-pr
```

</td>
<td>🧪 Experimental</td>
<td>Kotlin プロジェクトの PR を複数 subagent 並列で探索的に検証する運用規約</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/verify-exploratory-nightly.ja.md">verify-exploratory-nightly</a></td>
<td>

```sh
gh skill install tbsten/skills verify-exploratory-nightly
```

</td>
<td>🧪 Experimental</td>
<td>nightly CI から main を 60 分 single-shot で探索検証し、発見を Markdown に書き出す</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/pr-fix-loop.ja.md">pr-fix-loop</a></td>
<td>

```sh
gh skill install tbsten/skills pr-fix-loop
```

</td>
<td>✅ Active</td>
<td>複数 PR を並行して green に。CI 失敗の分類・修正委譲、コメント対応、stacked PR の rebase 連鎖</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/visual-explanation.ja.md">visual-explanation</a></td>
<td>

```sh
gh skill install tbsten/skills visual-explanation
```

</td>
<td>🧪 Experimental</td>
<td>PR・チケットの説明に最初の 1 枚の図を付ける (撮影・SHA 固定で添付・本文検証)</td>
</tr>
<tr>
<td>🟡 テスト・検証</td>
<td><a href="./skills/check-method-level.ja.md">check-method-level</a></td>
<td>

```sh
gh skill install tbsten/skills check-method-level
```

</td>
<td>🧪 Experimental</td>
<td>テスト・動作確認の方法の強さを 9 軸で採点し、script で検証レベルを算出</td>
</tr>
<tr>
<td></td>
<td><a href="./skills/feedback-mode.ja.md">feedback-mode</a></td>
<td>

```sh
gh skill install tbsten/skills feedback-mode
```

</td>
<td>🧪 Experimental</td>
<td>debug ビルド限定のフィードバックモードをアプリに組み込み、溜まった記録を Claude Code に消化させる</td>
</tr>
<tr>
<td>🟠 Agent / Skill 開発</td>
<td><a href="./skills/workflow-skill-creator.ja.md">workflow-skill-creator</a></td>
<td>

```sh
gh skill install tbsten/skills workflow-skill-creator
```

</td>
<td>🧪 Experimental</td>
<td>外枠を script が進め、判断と失敗時の対処だけ agent に聞くワークフロー skill を作る</td>
</tr>
</table>

## 📝 利用可能なルール

<table>
<tr>
<th>グループ</th>
<th>ルール</th>
<th>インストール</th>
<th>ステータス</th>
<th>説明</th>
</tr>
<tr>
<td>🟢 Kotlin / Android アプリ開発</td>
<td><a href="./rules/kmp-snapshot-testing.ja.md">kmp-snapshot-testing</a></td>
<td>

```sh
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-snapshot-testing
```

</td>
<td>🧪 Experimental</td>
<td>Kotlin Multiplatform プロジェクト向けスナップショット PBT テストルール</td>
</tr>
<tr>
<td></td>
<td><a href="./rules/kmp-layered-architecture.ja.md">kmp-layered-architecture</a></td>
<td>

```sh
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-layered-architecture
```

</td>
<td>🧪 Experimental</td>
<td>Kotlin Multiplatform + Compose プロジェクト向け 4 層アーキテクチャ</td>
</tr>
<tr>
<td>⚫️ Git / GitHub</td>
<td><a href="./rules/visual-explanation.ja.md">visual-explanation</a></td>
<td>

```sh
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- visual-explanation
```

</td>
<td>🧪 Experimental</td>
<td>PR・チケットの説明の頭に図・スクショ・実際の出力を付けさせる</td>
</tr>
</table>

<details>

<summary> ルールのインストール方法 </summary>

ルールは `rules/install.sh` 経由でインストールする。`RULE.md` を `.claude/rules/` に、ルールが参照するファイル (ドキュメントなど) をカレントディレクトリにダウンロードする。

```sh
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- <rule-name>
```

#### オプション

| オプション | 説明 |
|---|---|
| `as=<name>` | デフォルト名の代わりに `.claude/rules/<name>.md` として保存 |
| `--ref=<ref>` or `-r=<ref>` | ダウンロード元の Git ref (ブランチ名、タグ、コミットハッシュ)。デフォルト: `main` |

#### 例

```sh
# カスタム名でインストール
curl -fsSL https://rules.tbsten.me/i | bash -s -- kmp-layered-architecture as=my-architecture

# 特定ブランチからインストール
curl -fsSL https://rules.tbsten.me/i | bash -s -- kmp-snapshot-testing --ref=feature/new-rule

# 特定コミットからインストール
curl -fsSL https://rules.tbsten.me/i | bash -s -- kmp-snapshot-testing -r=abc1234
```

</details>

## 💬 利用可能なプロンプト

スキルをインストールせずに、その場で 1 回実行して使うプロンプト集。「実行」列のプロンプトをコピーして Claude Code に貼り付けると実行できる。

<table>
<tr>
<th>グループ</th>
<th>プロンプト</th>
<th>実行</th>
<th>ステータス</th>
<th>説明</th>
</tr>
<tr>
<td>🟢 Kotlin / Android アプリ開発</td>
<td><a href="./prompts/kmp-snapshot-testing-setup.ja.md">kmp-snapshot-testing-setup</a></td>
<td>

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kmp-snapshot-testing-setup/PROMPT.md を取得して、その指示に従って実行して
```

</td>
<td>🧪 Experimental</td>
<td>KMP + Compose 向けスナップショットテスト基盤のセットアップ (skill のプロンプト版)</td>
</tr>
<tr>
<td>🟣 Kotlin ライブラリ/ツール開発</td>
<td><a href="./prompts/kotlin-compiler-plugin-setup.ja.md">kotlin-compiler-plugin-setup</a></td>
<td>

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-compiler-plugin-setup/PROMPT.md を取得して、その指示に従って実行して
```

</td>
<td>🧪 Experimental</td>
<td>Kotlin Compiler Plugin プロジェクトのセットアップ (skill のプロンプト版)</td>
</tr>
<tr>
<td></td>
<td><a href="./prompts/kotlin-maven-central-publish.ja.md">kotlin-maven-central-publish</a></td>
<td>

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-maven-central-publish/PROMPT.md を取得して、その指示に従って実行して
```

</td>
<td>🧪 Experimental</td>
<td>Kotlin/KMP 向け Maven Central 公開設定 (skill のプロンプト版)</td>
</tr>
<tr>
<td></td>
<td><a href="./prompts/ksp-plugin-setup.ja.md">ksp-plugin-setup</a></td>
<td>

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/ksp-plugin-setup/PROMPT.md を取得して、その指示に従って実行して
```

</td>
<td>🧪 Experimental</td>
<td>KSP プラグインプロジェクトをスキャフォールド (skill のプロンプト版)</td>
</tr>
<tr>
<td>🔵 Web フロントエンド</td>
<td><a href="./prompts/react-vite-supabase-setup.ja.md">react-vite-supabase-setup</a></td>
<td>

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/react-vite-supabase-setup/PROMPT.md を取得して、その指示に従って実行して
```

</td>
<td>🧪 Experimental</td>
<td>React + Vite + Supabase の Web アプリをスキャフォールド (skill のプロンプト版)</td>
</tr>
</table>

## 🤝 スキル / ルールのコントリビュート

次の skill を使うと、このリポジトリへの Pull Request を作成できる。

<table>
<tr>
<th>スキル</th>
<th>インストール</th>
<th>ステータス</th>
<th>説明</th>
</tr>
<tr>
<td><a href="./skills/contribute-skill.ja.md">contribute-skill</a></td>
<td>

```sh
gh skill install tbsten/skills contribute-skill
```

</td>
<td>✅ Active</td>
<td>プロジェクトの知見をスキルとしてパッケージし TBSten/skills に PR を作成</td>
</tr>
<tr>
<td><a href="./skills/contribute-rule.ja.md">contribute-rule</a></td>
<td>

```sh
gh skill install tbsten/skills contribute-rule
```

</td>
<td>✅ Active</td>
<td>プロジェクトの知見をルールとしてパッケージし TBSten/skills に PR を作成</td>
</tr>
<tr>
<td><a href="./skills/contribute-prompt.ja.md">contribute-prompt</a></td>
<td>

```sh
gh skill install tbsten/skills contribute-prompt
```

</td>
<td>🧪 Experimental</td>
<td>プロジェクトの知見をプロンプトとしてパッケージし TBSten/skills に PR を作成</td>
</tr>
<tr>
<td><a href="./skills/contribute-batch.ja.md">contribute-batch</a></td>
<td>

```sh
gh skill install tbsten/skills contribute-batch
```

</td>
<td>🧪 Experimental</td>
<td>複数の知見を skill / rule / prompt に仕分けし TBSten/skills に 1 つの PR を作成</td>
</tr>
</table>

<details>

<summary> ❌ Archived スキル / ルール / プロンプト </summary>

<table>
<tr>
<th>名前</th>
<th>インストール / 実行</th>
<th>ステータス</th>
<th>説明</th>
</tr>
<tr>
<td><a href="./skills/github-get-attachment-url.ja.md">github-get-attachment-url</a></td>
<td>

```sh
gh skill install tbsten/skills github-get-attachment-url
```

</td>
<td>❌ Archived</td>
<td>ローカルファイルを GitHub にアップロード (GitHub CLI v2.99.0 の <code>--attach</code> フラグで代替)</td>
</tr>
<tr>
<td><a href="./rules/kmp-error-handling.ja.md">kmp-error-handling</a></td>
<td>

```sh
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-error-handling
```

</td>
<td>❌ Archived</td>
<td>KMP + Compose のエラーハンドリング規約 (skill の kotlin-error-handling に移行)</td>
</tr>
</table>

</details>
