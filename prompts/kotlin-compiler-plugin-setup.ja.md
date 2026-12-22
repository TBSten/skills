# kotlin-compiler-plugin-setup プロンプト

[English](./kotlin-compiler-plugin-setup.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

[kotlin-compiler-plugin スキル](../skills/kotlin-compiler-plugin.ja.md) (setup モード) を、一回限りのプロンプトにしたもの。スキルをインストールせずに、Kotlin Compiler Plugin のマルチモジュール Gradle プロジェクトを一式セットアップする。含まれるのは buildSrc convention plugins、compiler-plugin (FIR + IR)、Gradle plugin ラッパー、Kotlin Multiplatform runtime、ユニットテスト (kctfork + Kotest)、インテグレーションテスト。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-compiler-plugin-setup/PROMPT.md を取得して、その指示に従って実行して
```

## 何をするか

- セットアップ開始前にプロジェクト名・Group ID・Plugin ID・セットアップ範囲・Kotlin/Java バージョンを確認
- リポジトリを sparse clone し、`scripts/scaffold.sh` をそのまま実行する (ファイルの中身を手で書き写さない)。script は `example/` の skeleton から、名前・パッケージ・ID をすべて置き換えた状態で次を一括生成する
  - settings + version catalog、buildSrc convention plugins
  - compiler-plugin と、AutoService + KSP の登録クラス群 (CommandLineProcessor / CompilerPluginRegistrar、`supportsK2 = true`、no-op IR transformer、FIR registrar)
  - KMP runtime、gradle-plugin ラッパー (KotlinCompilerPluginSupportPlugin)
  - kctfork + Kotest のユニットテスト、`kotlinCompilerPluginClasspath` を使う JVM/KMP インテグレーションテスト
- 生成結果をエージェントがレビューする (Plugin ID・パッケージ・バージョンが正しいか、置き換え漏れが無いか)
- ビルド確認 (`jvmTest` + インテグレーションテスト実行) を行い、必要に応じて Multi-Kotlin Version Support の戦略も案内

## 参照ファイル

スキルをローカルにインストールする代わりに、エージェントは以下を GitHub から取得する:

- [skills/kotlin-compiler-plugin/scripts/scaffold.sh](https://github.com/TBSten/skills/blob/main/skills/kotlin-compiler-plugin/scripts/scaffold.sh) — sparse clone 後にローカル実行する scaffold script
- [skills/kotlin-compiler-plugin/example/](https://github.com/TBSten/skills/tree/main/skills/kotlin-compiler-plugin/example) — 完全なプロジェクト skeleton (Gradle ビルドファイル + `Example` prefix の Kotlin ソース)
- [skills/kotlin-compiler-plugin/references/setup/](https://github.com/TBSten/skills/tree/main/skills/kotlin-compiler-plugin/references/setup) — plugin 登録、Gradle plugin 実装、テストパターン、publish convention、multi-version セットアップの設計解説

## 関連

- スキル版: [skills/kotlin-compiler-plugin](../skills/kotlin-compiler-plugin.ja.md) — `gh skill install tbsten/skills kotlin-compiler-plugin` でインストール
