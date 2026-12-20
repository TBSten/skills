# kmp-snapshot-testing-setup プロンプト

[English](./kmp-snapshot-testing-setup.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

[dev-kmp-snapshot-testing スキル](../skills/dev-kmp-snapshot-testing.ja.md) の一回限りプロンプト版。スキルをインストールせずに、Kotlin Multiplatform + Compose プロジェクトへスナップショットテスト基盤 (convention plugins、Kotest PBT 基底クラス、snapshot-diff シェルスクリプト) をセットアップする。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kmp-snapshot-testing-setup/PROMPT.md を取得して、その指示に従って実行して
```

## 何をするか

- skills リポジトリを sparse clone し、同梱の `scripts/install.sh` をそのまま実行する
  (必須: `--project` / `--package`、任意: `--module-path`, `--ui-module-path`,
  `--skip-compose`, `--dry-run`, `--force`)。冪等な script が以下を行う:
  - `gradle/libs.versions.toml` に Kotest / Turbine / kotlinx-serialization / coroutines-test のエントリを追加
  - build-logic の convention plugins (`convention-kmp-test`, `convention-kmp-snapshot-testing`, `SnapshotReportTask`) を ProjectConfig FQCN / モジュールパス置換付きでコピー
  - コアテスト基盤モジュールを作る。build.gradle.kts と 26 のソース (`shouldMatchSnapshot`, `StateHolderSnapshotPbtSpec`, `LogicSnapshotPbtSpec`, `KotlinCodeFormat`, PBT ユーティリティ)
  - Compose テストモジュールを作る。build.gradle.kts と `ComposeSnapshotPbtSpec`, `runComposableSnapshotTest`
  - `settings.gradle.kts` への include の追記とパッケージの置換まで行う
  - スナップショット差分ワークフロー用シェルスクリプトを配置 (`tools/snapshot-diff.sh` + step スクリプト)
  - ルート `build.gradle.kts` に `cleanSnapshotOutputDir` タスクを登録
  - 末尾に結果 JSON を 1 行出力 (conflicts / warnings / manual follow-ups)
- その後 AI エージェントが JSON をレビューし、プロジェクト固有のフォローアップを行う。build-logic への serialization plugin の classpath 追加、`convention-kmp` の読み替え、`AppTheme` / `WithTestGraph` の調整がこれにあたる。最後に対象モジュールへプラグインを適用し、`./gradlew compileKotlinJvm` でビルドを確認する

## 参照ファイル

プロンプトはローカルのスキルインストールの代わりに、以下を GitHub から取得する:

- [skills/dev-kmp-snapshot-testing/scripts/install.sh](https://github.com/TBSten/skills/blob/main/skills/dev-kmp-snapshot-testing/scripts/install.sh) — 以下すべての配置・置換を行うインストールスクリプト
- [skills/dev-kmp-snapshot-testing/example/build-logic/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/build-logic) — convention plugins とレポートタスク
- [skills/dev-kmp-snapshot-testing/example/core-testing-snapshot/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/core-testing-snapshot) — コアテスト基盤モジュールの build ファイルテンプレート + ソース (26 ファイル)
- [skills/dev-kmp-snapshot-testing/example/ui-core-testing/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/ui-core-testing) — Compose PBT テストモジュールの build ファイルテンプレート + ソース
- [skills/dev-kmp-snapshot-testing/example/tools/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/tools) — snapshot-diff シェルスクリプト
- [skills/dev-kmp-snapshot-testing/references/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/references) — アーキテクチャドキュメント

## 関連

- スキル版: [skills/dev-kmp-snapshot-testing](../skills/dev-kmp-snapshot-testing.ja.md) — `gh skill install tbsten/skills dev-kmp-snapshot-testing` でインストール
