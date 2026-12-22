# ksp-plugin-setup プロンプト

[English](./ksp-plugin-setup.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

[dev-ksp-plugin スキル](../skills/dev-ksp-plugin.ja.md)を、インストールせずに 1 回だけ使えるようにしたプロンプト版。
KSP plugin (Symbol Processor) のプロジェクトの雛形を一式作る。
構成は、[cream.kt](https://github.com/TBSten/cream) が改良を重ねてたどり着いたものに合わせる。
雛形には、runtime / ksp / test の 3 モジュール、4 層の processor 設計、golden ファイルによるテスト基盤、作るプロジェクトに置くアーキテクチャの rule が含まれる。

## 実行方法

以下を Claude Code (または任意のコーディングエージェント) に貼り付ける:

```
https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/ksp-plugin-setup/PROMPT.md を取得して、その指示に従って実行して
```

## 何をするか

プロンプトを受け取った AI が、次の順に進める。

- 開始前にプロジェクト名・パッケージ名/Group ID・最初のアノテーション名・セットアップ範囲・Kotlin/KSP バージョンをユーザーに確認する
- リポジトリを sparse clone して `scripts/scaffold.sh` を実行する。AI は手作業でコピー・置換しない。script が毎回同じ結果になるように行うのは次のとおり
  - `example/` のコピーと、ディレクトリをソースセットの構成に合わせて置き直すこと
  - 全プレースホルダーの置換と、`Greeting*` / `Example*` 系のファイル名の変更
  - `META-INF/services` の配置、path-scoped な `.claude/rules/*.md` 5 ファイルの配置
- スキャフォールドされる内容:
  - Gradle 基盤 (SSoT の version catalog、included build `buildLogic`、`ksp.incremental=false`)
  - runtime モジュール (アノテーション宣言のみ・KMP 全ターゲット)
  - JVM だけの ksp モジュール (直下の 3 ファイルと `feature/` `core/` `options/` `util/`。依存は一方向)
  - KSP × KMP workaround 付きの `test` モジュール
  - kctfork + golden + Konsist のテスト基盤、GitHub Actions matrix CI
- 置いたファイルの一覧と層の分け方を AI がレビューする
- `scripts/verify.sh` (4 つのビルド確認。ログは `.local/tmp/`) を実行し、golden を初めて記録して、その中身を確かめる

## 参照ファイル

AI はスキルをローカルにインストールする代わりに、次を GitHub から sparse clone して使う。

- [skills/dev-ksp-plugin/scripts/](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/scripts) — `scaffold.sh` (コピー・置換・名前の変更の仕様の SSoT) と `verify.sh` (ビルド確認)
- [skills/dev-ksp-plugin/example/](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/example) — build ファイル、processor 骨組み、テスト基盤、CI workflow
- [skills/dev-ksp-plugin/references/](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/references) — ビルド/CI の詳細、processor の設計判断、テスト基盤ガイド
- [skills/dev-ksp-plugin/assets/rules/](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/assets/rules) — `.claude/rules/*.md` のテンプレート

## 関連

- スキル版: [skills/dev-ksp-plugin](../skills/dev-ksp-plugin.ja.md) — `gh skill install tbsten/skills dev-ksp-plugin` でインストール
- [kotlin-maven-central-publish](./kotlin-maven-central-publish.ja.md) — Maven Central への公開の全手順。このプロンプトは公開の部分をこちらに任せる
