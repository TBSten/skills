# dev-kmp-snapshot-testing スキル

[English](./dev-kmp-snapshot-testing.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin Multiplatform + Compose プロジェクトにスナップショットテスト基盤をセットアップする [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。

## クイックスタート

### 1. スキルをインストール:

```bash
gh skill install tbsten/skills dev-kmp-snapshot-testing
```

### 2. AI エージェントに依頼:

```
スナップショットテスト基盤をセットアップして。
```

## インストールの仕組み

ファイルの配置とテキストの置換は、[`scripts/install.sh`](./dev-kmp-snapshot-testing/scripts/install.sh) が一括で行う。
オプションは、必須が `--project` / `--package`、任意が `--module-path` / `--ui-module-path` /
`--skip-compose` / `--dry-run` / `--force` である。script は冪等で、再実行しても
catalog エントリや `settings.gradle.kts` の include を二重に追記しない。
`--force` なしでは既存ファイルを上書きしない。実行結果は、出力の最後に 1 行の JSON
(conflicts / warnings / manual follow-ups) で出る。
その後、AI エージェントがプロジェクト固有の残りの作業とビルド確認を行う。
残りの作業は、build-logic への serialization plugin classpath の追加、`AppTheme` / `WithTestGraph` の調整、
catalog alias の整合である。

## セットアップされるもの

### ビルドロジック (Convention Plugins)

| ファイル | 説明 |
|---|---|
| `convention-kmp-test.gradle.kts` | Kotest, Turbine, coroutines-test を commonTest/jvmTest に追加 |
| `convention-kmp-snapshot-testing.gradle.kts` | jvmSnapshotTest 用のコンパイルと、Record/Verify/Report タスクを登録 |
| `SnapshotReportTask.kt` | 差分レポート生成 (JSON + Markdown + HTML) |

### テストモジュール

| モジュール | 主要コンポーネント |
|---|---|
| `core/testing/snapshot` | build.gradle.kts (テンプレート), ProjectConfig, shouldMatchSnapshot, StateHolderSnapshotPbtSpec, LogicSnapshotPbtSpec, KotlinCodeFormat, PBT ユーティリティ |
| `ui/core/testing` | build.gradle.kts (テンプレート), ComposeSnapshotPbtSpec, runComposableSnapshotTest |

install script は、どちらのモジュールについても `settings.gradle.kts` への include と
version catalog への追記まで行う。version catalog (`gradle/libs.versions.toml`) に追記するのは、
kotest / turbine / kotlinx-serialization / coroutines-test のエントリである。

### シェルスクリプト

| スクリプト | 説明 |
|---|---|
| `tools/snapshot-diff.sh` | オーケストレーター: worktree ベースの record → verify → report |
| `tools/snapshot-diff/step1-5` | diff ワークフローの各ステップ |

## セットアップ後の使い方

```bash
# main ブランチとのスナップショット差分を確認
./tools/snapshot-diff.sh -before=main

# PBT 反復数を減らして高速チェック
./tools/snapshot-diff.sh -before=main -pbt-iteration=10

# build/snapshots/result.html でビジュアルレポートを確認
```
