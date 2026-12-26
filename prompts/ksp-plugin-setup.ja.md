# ksp-plugin-setup プロンプト

[English](./ksp-plugin-setup.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

KSP plugin (Symbol Processor) のプロジェクトの雛形を一式作るプロンプト。
構成は、[cream.kt](https://github.com/TBSten/cream) が改良を重ねてたどり着いたものに合わせる。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/ksp-plugin-setup/PROMPT.md を取得して、その指示に従って実行して
```

インストールは要らない。繰り返し使うなら、スキル版の [dev-ksp-plugin](../skills/dev-ksp-plugin.ja.md) を `gh skill install tbsten/skills dev-ksp-plugin` で入れる。

## 何が起きるか

1. AI がプロジェクト名・パッケージ名/Group ID・最初のアノテーション名・セットアップ範囲・Kotlin/KSP バージョンをユーザーに確認する
2. AI がこのリポジトリを sparse clone し、スキル版の [`scaffold.sh`](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/scripts) を実行する。コピーや置換を AI が手作業で行わないので、毎回同じ結果になる
3. AI が置いたファイルの一覧と層の分け方をレビューする
4. `verify.sh` でビルドを確かめ、golden を初めて記録して、その中身を確かめる

できあがるプロジェクトには次が入る。

- Gradle 基盤 (SSoT の version catalog、included build `buildLogic`、`ksp.incremental=false`)
- runtime モジュール (アノテーション宣言のみ・KMP 全ターゲット)
- JVM だけの ksp モジュール (直下の 3 ファイルと `feature/` `core/` `options/` `util/`。依存は一方向)
- KSP × KMP workaround 付きの `test` モジュール
- kctfork + golden + Konsist のテスト基盤、GitHub Actions matrix CI
- 構成を崩さないための path-scoped な `.claude/rules/*.md` 5 ファイル

Maven Central への公開は、このプロンプトでは行わない。[kotlin-maven-central-publish](./kotlin-maven-central-publish.ja.md) に任せる。
