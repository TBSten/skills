# kotlin-compiler-plugin-setup プロンプト

[English](./kotlin-compiler-plugin-setup.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin Compiler Plugin のマルチモジュール Gradle プロジェクトを一式セットアップする、一回限りのプロンプト。
スキルをインストールせずに、URL を貼るだけで使える。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-compiler-plugin-setup/PROMPT.md を取得して、その指示に従って実行して
```

## 何が起きるか

1. プロジェクト名・Group ID・Plugin ID・セットアップ範囲・Kotlin/Java バージョンを確認する
2. リポジトリを sparse clone し、[`scaffold.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-compiler-plugin/scripts/scaffold.sh) で、名前・パッケージ・ID を置き換えたプロジェクトを生成する
3. 生成結果をエージェントがレビューし (Plugin ID・パッケージ・バージョン・置き換え漏れ)、`jvmTest` とインテグレーションテストでビルドを確かめる。必要に応じて、複数の Kotlin バージョンに対応する方法も案内する

生成されるもの:

- settings + version catalog、buildSrc convention plugins
- compiler-plugin (FIR + IR)
- Gradle plugin ラッパー (KotlinCompilerPluginSupportPlugin)
- Kotlin Multiplatform runtime
- kctfork + Kotest のユニットテストと、JVM/KMP のインテグレーションテスト

## 関連

- スキル版: [kotlin-compiler-plugin](../skills/kotlin-compiler-plugin.ja.md)。セットアップ後の開発・レビュー・Kotlin バージョン対応も任せたいときはこちらを入れる (`gh skill install tbsten/skills kotlin-compiler-plugin`)
- 生成のもとになる skeleton と設計の解説は、スキルの [`example/`](https://github.com/TBSten/skills/tree/main/skills/kotlin-compiler-plugin/example) と [`references/setup/`](https://github.com/TBSten/skills/tree/main/skills/kotlin-compiler-plugin/references/setup) にある
