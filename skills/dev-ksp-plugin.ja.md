# dev-ksp-plugin

[English](./dev-ksp-plugin.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

KSP plugin (Symbol Processor) のプロジェクトを、[cream.kt](https://github.com/TBSten/cream) が実運用でたどり着いた構成で一式生成する [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。
生成先にアーキテクチャのルールも置き、作った後も構成が崩れないようにする。

## インストール

```bash
gh skill install tbsten/skills dev-ksp-plugin
```

インストール不要の一回限り版は [`ksp-plugin-setup` プロンプト](../prompts/ksp-plugin-setup.ja.md) にある。

## 使い方

AI エージェントに次のように頼む。

```
KSP プラグインのプロジェクトをセットアップして。
```

エージェントはプロジェクト名・パッケージ名・最初のアノテーション名などを確認してから、次の順に進める。

1. [`scripts/scaffold.sh`](./dev-ksp-plugin/scripts/scaffold.sh) で [`example/`](./dev-ksp-plugin/example/) をコピーし、名前とパッケージを置き換える
2. 生成されたファイルをレビューする
3. [`scripts/verify.sh`](./dev-ksp-plugin/scripts/verify.sh) で ksp のテスト・golden・`jvmTest`・ktlint・`apiCheck` を回す
4. 初めて記録された golden と公開 API の dump (`api/*.api`) の中身を確かめる

## 生成されるもの

runtime / ksp / test の 3 モジュールと、ビルド設定を共有する `buildLogic/` (included build) を作る。

| モジュール | 説明 |
|---|---|
| `<project-name>-runtime/` | アノテーション宣言**のみ** (実行時ロジックゼロ)。そのため KMP の全ターゲットに対応する。publish 対象 |
| `<project-name>-ksp/` | processor 本体。JVM only (KSP の制約)、context parameters で記述。publish 対象 |
| `test/` | KMP 統合テスト。processor を実際に適用し、生成コードの振る舞いを全ターゲットで検証 |
| `buildLogic/` | root の version catalog を共有する included build。convention は `buildLogic.lint` と `buildLogic.publish` |

ほかに次のものがそろう。

- **processor の層構成** — root の 3 ファイル (`SymbolProcessor` / `Provider` / `ProcessContext`) の下に、feature / core / options / util の 4 層を置く。依存は `feature → core → util` の一方向にする
- **テスト基盤** — kctfork による実コンパイルの e2e テストと、入力と生成物を 1 つの Markdown にまとめる golden。option の組み合わせごとの snapshot と、Konsist による層の依存の自動検査もある
- **ビルドと CI** — version catalog (Kotlin 2.4 / KSP 2.3 / AGP 9) と、binary-compatibility-validator による公開 API の固定。GitHub Actions の matrix CI と、GitHub Release で動く publish もある
- **規約ファイル** — 生成先の `.claude/rules/` に 5 ファイル。Konsist のテストと対になっているので、依存のルールを変えたら同じコミットでテストも直す

各ファイルの役割と設計判断は [`references/`](./dev-ksp-plugin/references/) にある。

## 前提条件

- Gradle wrapper (無ければ先に `gradle wrapper` で作る)
- Android SDK の場所 (`ANDROID_HOME` か `local.properties` の `sdk.dir`)。無ければ [`scripts/verify.sh`](./dev-ksp-plugin/scripts/verify.sh) が直し方を出して止まる
- Maven Central への公開の完全な手順 (GPG・secrets・Sonatype) は扱わない。[`kotlin-maven-central-publish`](./kotlin-maven-central-publish.ja.md) を使う
- symbol processor ではなく Kotlin **compiler** plugin (FIR/IR) を作るなら [`kotlin-compiler-plugin`](./kotlin-compiler-plugin.ja.md) を使う
