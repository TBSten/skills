# kmp-snapshot-testing-setup プロンプト

[English](./kmp-snapshot-testing-setup.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

[dev-kmp-snapshot-testing スキル](../skills/dev-kmp-snapshot-testing.ja.md) を、一回だけ実行するプロンプトにしたもの。スキルをインストールせずに、Kotlin Multiplatform + Compose プロジェクトへスナップショットテスト基盤 (convention plugins、Kotest PBT 基底クラス、snapshot-diff シェルスクリプト) をセットアップする。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kmp-snapshot-testing-setup/PROMPT.md を取得して、その指示に従って実行して
```

## 何をするか

- skills リポジトリを sparse clone し、同梱の `scripts/install.sh` をそのまま実行する
  (必須: `--project` / `--package`、任意: `--module-path`, `--ui-module-path`,
  `--skip-compose`, `--dry-run`, `--force`)。この script は何度実行しても同じ結果になり (冪等)、次を行う:
  - `gradle/libs.versions.toml` に Kotest / Turbine / kotlinx-serialization / coroutines-test のエントリを追加
  - build-logic の convention plugins (`convention-kmp-test`, `convention-kmp-snapshot-testing`, `SnapshotReportTask`) をコピーし、ProjectConfig の FQCN とモジュールパスを置き換える
  - コアテスト基盤モジュールを作り、build.gradle.kts と 26 個のソース (`shouldMatchSnapshot`, `StateHolderSnapshotPbtSpec`, `LogicSnapshotPbtSpec`, `KotlinCodeFormat`, PBT ユーティリティ) を置く
  - Compose テストモジュールを作り、build.gradle.kts と `ComposeSnapshotPbtSpec`, `runComposableSnapshotTest` を置く
  - `settings.gradle.kts` に include を追記し、パッケージ名を置き換える
  - スナップショットの差分を確かめるワークフロー用のシェルスクリプトを配置 (`tools/snapshot-diff.sh` と、段階ごとの step スクリプト)
  - ルート `build.gradle.kts` に `cleanSnapshotOutputDir` タスクを登録
  - 最後に、結果の JSON (conflicts / warnings / manual follow-ups) を 1 行で出力する
- その後、AI エージェントが JSON を確認し、プロジェクトごとに必要な残りの作業を行う。build-logic の classpath に serialization plugin を足すこと、`convention-kmp` の読み替え、`AppTheme` / `WithTestGraph` の調整がこれにあたる。最後に対象モジュールへプラグインを適用し、`./gradlew compileKotlinJvm` でビルドを確認する

## 参照ファイル

スキルをローカルにインストールする代わりに、プロンプトは次のファイルを GitHub から取得する:

- [skills/dev-kmp-snapshot-testing/scripts/install.sh](https://github.com/TBSten/skills/blob/main/skills/dev-kmp-snapshot-testing/scripts/install.sh) — 以下すべての配置・置換を行うインストールスクリプト
- [skills/dev-kmp-snapshot-testing/example/build-logic/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/build-logic) — convention plugins とレポートタスク
- [skills/dev-kmp-snapshot-testing/example/core-testing-snapshot/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/core-testing-snapshot) — コアテスト基盤モジュールの build ファイルテンプレート + ソース (26 ファイル)
- [skills/dev-kmp-snapshot-testing/example/ui-core-testing/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/ui-core-testing) — Compose PBT テストモジュールの build ファイルテンプレート + ソース
- [skills/dev-kmp-snapshot-testing/example/tools/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/tools) — snapshot-diff シェルスクリプト
- [skills/dev-kmp-snapshot-testing/references/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/references) — アーキテクチャドキュメント

## 関連

- スキル版: [skills/dev-kmp-snapshot-testing](../skills/dev-kmp-snapshot-testing.ja.md) — `gh skill install tbsten/skills dev-kmp-snapshot-testing` でインストール
