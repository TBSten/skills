# intellij-plugin-dev

[English](./intellij-plugin-dev.md)

IntelliJ Platform / Android Studio 向けプラグインを、人手を最小化してエージェント主導で開発するための、ツールと進め方のリファレンス。Jewel/Compose の tool window、Kotlin Analysis API の frontend、gutter line marker を持つプラグインを実装して得た知見をまとめている。

## 中心となる考え方

IDE プラグインは「実装したものを IDE に入れて手で触る」以外の検証手段がそろっているか分からず、フィードバックループを組めるかが最初のリスクになる。このスキルは検証を **6 チャネル**に分け、次の 2 本を主軸にする。

- **正しさ = ヘッドレス機能テスト** (`BasePlatformTestCase` + Kotlin Analysis API)
- **見た目 = headless PNG 自己目視** (`renderComposeScene` + standalone Jewel)

実 IDE を起動する検証 (Driver / 実機の Android Studio) は毎回ではなく、定期的なチェックポイントでだけ回す。これにより実装→検証→修正の大半を人手なしで回せる。

## できること

1. **build 基盤を組む** — `compileKotlin`・`buildPlugin`・`runIde` が通るところまで配線する。対象は intellijPlatform (v2) / bundled Kotlin(AA)・Jewel・Compose・Skiko / JBR21 / K2 / since-until。動く scaffold を [`example/`](./intellij-plugin-dev/example/) として同梱し、[`scripts/scaffold.sh`](./intellij-plugin-dev/scripts/scaffold.sh) で自分のリポジトリに生成できる
2. **機能テストを書く** — 注釈を Analysis API (K2) で解析する frontend を `BasePlatformTestCase` 上でヘッドレスにテストする。ジェネリック注釈の型引数の解決、注釈スタブの fixture、無関係な logged error の抑制まで扱う
3. **見た目を headless で確かめる** — Jewel/Compose UI を `renderComposeScene` で PNG に描き出し、VRT golden と比べて見た目の崩れを検出する (透明な角の検査・managed clean・機械判定のゲートを含む)
4. **IDE に組み込む** — tool window (`addComposeTab`) / gutter line marker / エディタ追従 / ノード→ソースのナビ / PSI 挿入 (コード生成) の配線と、lifecycle・性能の罠の回避
5. **Driver スモークを足す** — 実 IDE を最小限だけ操作する E2E スモークを定期チェックポイントに組み込み、UI ツリー (locator) を調べる

## こんなときに使う

- 新しい IntelliJ / Android Studio プラグインの開発を始めるとき
- Jewel/Compose の tool window や gutter line marker を実装するとき
- 「Analysis API がテストで動かない」「注釈の型引数が取れない」で詰まったとき
- UI の見た目を IDE 起動なしで確認したい / VRT golden を組みたいとき
- エディタ追従・ノード→ソースのナビ・PSI 挿入 (コード生成) を配線したいとき
- 実 IDE を駆動する Driver スモークを足したいとき
- Android Studio と IntelliJ の build 番号のずれなど、固有の罠に当たったとき

## 動作の流れ

1. **Step 1**: SKILL.md の「中心思想」の節を読み、検証を 6 チャネルに分けて主軸 2 本 (機能テスト / PNG 目視) で回す方針を確認する
2. **Step 2**: 同梱の [`example/`](./intellij-plugin-dev/example/) から [`scripts/scaffold.sh`](./intellij-plugin-dev/scripts/scaffold.sh) でプラグインモジュールを生成し、`scripts/verify.sh --fresh` でビルドを確認する (script は読解・再実装せずそのまま実行する)。設計の解説は [`references/setup/`](./intellij-plugin-dev/references/setup/) (basics → preview → snapshot) を読む
3. **Step 3**: 実装したい観点に応じて usage reference を開く (機能テスト = `analysis-api-testing.md` / 見た目 = `headless-preview.md` / IDE 組み込み = `ide-integration.md`)
4. **Step 4**: headless では確かめられない対話やタイミングは、`driver-smoke.md` の Driver スモークを使って定期チェックポイントで確かめる
5. **Step 5**: Compose Desktop / IntelliJ 固有の罠に当たったら `gotchas.md` の索引から一次記載へ飛ぶ

## 同梱リソース

| ファイル | 内容 |
|---|---|
| [`example/`](./intellij-plugin-dev/example/) | references の snippet を矛盾なく 1 つのプロジェクトにまとめた、動く scaffold (`com.example.intellijplugindev`・独立 Gradle ビルド): build 配線 / plugin.xml / Compose tool window + 共有 Composable / `PreviewMain.kt`・`PreviewChecks.kt` / AA テスト harness / 雛形テスト (`ToolWindowEP.EP_NAME` での Tool Window 登録検査・最小の AA スモーク・preview ゲート)。コード片の SSoT |
| [`scripts/scaffold.sh`](./intellij-plugin-dev/scripts/scaffold.sh) | [`example/`](./intellij-plugin-dev/example/) から新規プラグインモジュールを生成する (`--dest` / `--package` / `--plugin-id` / `--plugin-name`、任意で `--tool-window-id` / `--vendor`、`--dry-run` / `--force`)。`rootProject.name` は `--dest` のディレクトリ名。`.gitignore` も生成 (既存なら触らない)。生成物のコメントは英語で repo 単体で読める。冪等 (`--force` なし上書き禁止)・末尾 1 行 JSON。`bash` を付けて呼ぶ |
| [`scripts/verify.sh`](./intellij-plugin-dev/scripts/verify.sh) | 生成したモジュールのビルド確認を決まった順に回す: `buildPlugin` → `test` → `updatePreview` (`--fresh` の時のみ。golden を生成・焼き直す) → `verifyPreview` → `verifyPlugin` (IDE をダウンロードするので `--with-verify-plugin` の時のみ)。`--only` / `--skip` / `--gradle-args`。Gradle wrapper が無ければ直し方を出して止まる。ログは `<project>/.local/tmp/<time>-<label>.log`、末尾 1 行 JSON |
| [`references/setup/basics.md`](./intellij-plugin-dev/references/setup/basics.md) | 基本 build 配線 (intellijPlatform / SDK 261 / bundled Kotlin(AA)・Jewel・Compose・Skiko / JBR21 / K2 / since-until)。統合ディストリの罠・stdlib 非同梱 |
| [`references/setup/preview.md`](./intellij-plugin-dev/references/setup/preview.md) | preview (headless PNG) を焼く build 配線 (source set 共有 / standalone Jewel・Compose Desktop / `:icons` / `updatePreview`・`verifyPreview` タスク登録) |
| [`references/setup/snapshot.md`](./intellij-plugin-dev/references/setup/snapshot.md) | VRT golden の配線 (`snapshots/preview` 置き場 / update=同期・verify=比較 / alpha=255・managed clean ゲート / CI ゲート) |
| [`references/analysis-api-testing.md`](./intellij-plugin-dev/references/analysis-api-testing.md) | 注釈を AA で解析する機能テスト。ジェネリック注釈の型引数解決 / 注釈スタブ fixture / 無関係 logged error の抑制 / 壊れたコードへの耐性 |
| [`references/headless-preview.md`](./intellij-plugin-dev/references/headless-preview.md) | `renderComposeScene` + Jewel standalone + VRT golden。推奨ワークフロー (baseline → verify → 目視 → 人間確認) と自動ゲート |
| [`references/ide-integration.md`](./intellij-plugin-dev/references/ide-integration.md) | tool window / `addComposeTab` / gutter line marker / エディタ追従 / ナビ / PSI 挿入 / lifecycle (stale race・dumb mode) / 性能 (background 化・cancellation・`runCatching` の罠) |
| [`references/driver-smoke.md`](./intellij-plugin-dev/references/driver-smoke.md) | 実 IDE を駆動する Driver スモーク。2 層構成 (機能テスト厚く + Driver 薄く) / UI ツリー (locator) の覗き方 / 内部デバッグ AnAction |
| [`references/gotchas.md`](./intellij-plugin-dev/references/gotchas.md) | Compose Desktop / IntelliJ 固有のハマりどころ (トラックパッドのピンチ操作が届かない・AS と IDEA の build 番号のずれ・描画方針の却下記録・headless preview の日本語表示・CI での golden と OS・classpath / サンドボックスの残骸) と各罠の索引 |

## 前提条件

- Kotlin プロジェクトと IntelliJ Platform Gradle Plugin (v2)
- ターゲット IDE: IntelliJ Platform 2026.1 (build 261) 系を実証済み。バージョンは各自のターゲット IDE に合わせて調整する
- UI を Jewel/Compose で組む場合は JBR 21 / Compose Desktop / Skiko / standalone Jewel
- Analysis API を使う場合は K2 有効化 (`idea.kotlin.plugin.use.k2` + `supportsKotlinPluginMode supportsK2="true"`)
- 任意: JetBrains MCP (`get_file_problems` などの事実確認に使える)

## インストール

```sh
gh skill install tbsten/skills intellij-plugin-dev
```
