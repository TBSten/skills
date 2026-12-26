# kmp-snapshot-testing-setup プロンプト

[English](./kmp-snapshot-testing-setup.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin Multiplatform + Compose プロジェクトに、スナップショットテストの基盤を入れる一回限りのプロンプト。
convention plugins、Kotest の PBT 基底クラス、スナップショットの差分を確かめるシェルスクリプトをまとめて配置する。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kmp-snapshot-testing-setup/PROMPT.md を取得して、その指示に従って実行して
```

インストール不要で使える。繰り返し使うなら、スキル版 [dev-kmp-snapshot-testing](../skills/dev-kmp-snapshot-testing.ja.md) を `gh skill install tbsten/skills dev-kmp-snapshot-testing` で入れる。
Compose を使わないプロジェクトなら、エージェントにそう伝えれば Compose 用のモジュールを省く。

## 実行すると起きること

1. skills リポジトリを sparse clone し、同梱の [`install.sh`](https://github.com/TBSten/skills/blob/main/skills/dev-kmp-snapshot-testing/scripts/install.sh) を実行する。この script は次を配置する (何度実行しても同じ結果になる)
   - `gradle/libs.versions.toml` への Kotest / Turbine / kotlinx-serialization / coroutines-test の追加
   - build-logic の convention plugins
   - コアのテスト基盤モジュールと、Compose 用のテストモジュール
   - スナップショットの差分を確かめるシェルスクリプト (`tools/snapshot-diff.sh` など)
2. エージェントが script の結果を見て、プロジェクトごとの残りの調整をする (build-logic の classpath、`AppTheme` / `WithTestGraph` など)
3. 対象モジュールにプラグインを適用し、`./gradlew compileKotlinJvm` でビルドを確かめる

配置されるファイルの中身は [`skills/dev-kmp-snapshot-testing/`](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing) にある。

## 前提条件

- build-logic (または buildSrc) があること。無ければ、このプロンプトの前に build-logic をセットアップする
- 既存のファイルは上書きせず、衝突として報告する
