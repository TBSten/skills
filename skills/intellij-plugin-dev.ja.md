# intellij-plugin-dev

[English](./intellij-plugin-dev.md)

IntelliJ Platform / Android Studio 向けプラグインを、人手をほとんど借りずにエージェントが実装・検証できるようにするリファレンス。
動く scaffold を同梱し、IDE を起動しなくても正しさと見た目を確かめられる進め方を示す。

## インストール

```sh
gh skill install tbsten/skills intellij-plugin-dev
```

## 使い方

AI エージェントに、作りたいものや詰まっていることをそのまま頼む。

```
IntelliJ プラグインを作りたい。scaffold から始めて
Jewel/Compose で tool window を作って
Analysis API がテストで動かない
renderComposeScene で見た目を確認して、VRT golden を組んで
```

新しく始めるときは、同梱の [`example/`](./intellij-plugin-dev/example/) から [`scripts/scaffold.sh`](./intellij-plugin-dev/scripts/scaffold.sh) で土台を生成し、[`scripts/verify.sh`](./intellij-plugin-dev/scripts/verify.sh) でビルドを確かめるところから進む。

## できること

1. **build を組む** — intellijPlatform (v2)・bundled Kotlin・Jewel・Compose・K2・since-until を配線し、`buildPlugin` と `runIde` が通る状態にする
2. **機能テストを書く** — 注釈を Analysis API (K2) で解析する処理を、`BasePlatformTestCase` 上でヘッドレスにテストする
3. **見た目を確かめる** — Jewel/Compose の UI を `renderComposeScene` で PNG に描き、VRT golden と比べて崩れを見つける
4. **IDE に組み込む** — tool window (`addComposeTab`)・gutter line marker・エディタ追従・ノードからソースへのナビ・PSI 挿入 (コード生成) を配線する
5. **Driver スモークを足す** — 実 IDE を最小限だけ操作する E2E スモークを、定期的なチェックポイントで回す

## 検証の考え方

IDE プラグインは「IDE に入れて手で触る」以外の確かめ方が見えにくい。
このスキルは検証を 6 つの経路に分け、次の 2 本を毎回の主軸にする。

- **正しさ** — ヘッドレス機能テスト (`BasePlatformTestCase` + Kotlin Analysis API)
- **見た目** — headless で描いた PNG をエージェント自身が見る (`renderComposeScene` + standalone Jewel)

実 IDE を起動する確認 (Driver・実機の Android Studio) は、毎回ではなく定期的なチェックポイントでだけ行う。
6 つの経路の一覧は [`SKILL.md`](./intellij-plugin-dev/SKILL.md) にある。

## 同梱物

| ファイル | 内容 |
|---|---|
| [`example/`](./intellij-plugin-dev/example/) | 動く scaffold 一式 (build 配線・plugin.xml・Compose の tool window・preview・AA テスト harness・雛形テスト) |
| [`scripts/scaffold.sh`](./intellij-plugin-dev/scripts/scaffold.sh) | [`example/`](./intellij-plugin-dev/example/) から新しいプラグインモジュールを生成する。既存のファイルは `--force` なしでは上書きしない |
| [`scripts/verify.sh`](./intellij-plugin-dev/scripts/verify.sh) | 生成したモジュールで `buildPlugin` → `test` → preview の検証を決まった順に回す |
| [`references/`](./intellij-plugin-dev/references/) | build 配線・機能テスト・headless preview・IDE 組み込み・Driver スモーク・ハマりどころの解説 |

ハマりどころ (Android Studio と IntelliJ の build 番号のずれなど) は [`references/gotchas.md`](./intellij-plugin-dev/references/gotchas.md) にまとめてある。

## 前提条件

- Kotlin プロジェクトと IntelliJ Platform Gradle Plugin (v2)
- ターゲット IDE: IntelliJ Platform 2026.1 (build 261) 系を実証済み。バージョンは各自のターゲット IDE に合わせて調整する
- UI を Jewel/Compose で組む場合は JBR 21 / Compose Desktop / Skiko / standalone Jewel
- Analysis API を使う場合は K2 有効化 (`idea.kotlin.plugin.use.k2` + `supportsKotlinPluginMode supportsK2="true"`)
- 任意: JetBrains MCP (`get_file_problems` などの事実確認に使える)
