# dev-kmp-snapshot-testing スキル

[English](./dev-kmp-snapshot-testing.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin Multiplatform + Compose プロジェクトにスナップショットテスト基盤をセットアップする [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。
入れたあとは、main などのブランチとのスナップショットの差分を、HTML のレポートで見られる。

## インストール

```bash
gh skill install tbsten/skills dev-kmp-snapshot-testing
```

## 使い方

AI エージェントに次のように頼む。

```
スナップショットテスト基盤をセットアップして。
```

## 何が起きるか

[`scripts/install.sh`](./dev-kmp-snapshot-testing/scripts/install.sh) がファイルの配置とテキストの置換を一括で行う。
その後、AI エージェントがプロジェクト固有の残りの作業 (build-logic への serialization plugin classpath の追加、`AppTheme` / `WithTestGraph` の調整、catalog alias の整合) とビルド確認を行う。

### 追加されるもの

| 種類 | ファイル・モジュール | 内容 |
|---|---|---|
| Convention Plugin | `convention-kmp-test.gradle.kts` | Kotest, Turbine, coroutines-test を commonTest/jvmTest に追加 |
| Convention Plugin | `convention-kmp-snapshot-testing.gradle.kts` | jvmSnapshotTest 用のコンパイルと、Record/Verify/Report タスクを登録 |
| Convention Plugin | `SnapshotReportTask.kt` | 差分レポート生成 (JSON + Markdown + HTML) |
| テストモジュール | `core/testing/snapshot` | ProjectConfig, shouldMatchSnapshot, StateHolderSnapshotPbtSpec, LogicSnapshotPbtSpec, KotlinCodeFormat, PBT ユーティリティ |
| テストモジュール | `ui/core/testing` | ComposeSnapshotPbtSpec, runComposableSnapshotTest |
| シェルスクリプト | `tools/snapshot-diff.sh` | worktree ベースで record → verify → report を回す (各ステップは `tools/snapshot-diff/step1-5`) |

2 つのテストモジュールは `settings.gradle.kts` に include される。
version catalog (`gradle/libs.versions.toml`) には kotest / turbine / kotlinx-serialization / coroutines-test のエントリが足される。

### セットアップ後の使い方

```bash
# main ブランチとのスナップショット差分を確認
./tools/snapshot-diff.sh -before=main

# PBT 反復数を減らして高速チェック
./tools/snapshot-diff.sh -before=main -pbt-iteration=10

# build/snapshots/result.html でビジュアルレポートを確認
```

## 前提・制約

- install script は冪等で、再実行しても catalog エントリや `settings.gradle.kts` の include を二重に追記しない
- 既存のファイルは上書きしない (上書きは `--force` を付けたときだけ)
