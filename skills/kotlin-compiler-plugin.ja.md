# kotlin-compiler-plugin

[English](./kotlin-compiler-plugin.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin K2 Compiler Plugin (FIR + IR) の開発を手伝う Claude Code スキル。
新しいプロジェクトの作成、設計の相談とレビュー、サポートする Kotlin バージョンの追加・削除、モジュールをまたいだクラスの収集を扱う。

## インストール

```bash
gh skill install tbsten/skills kotlin-compiler-plugin
```

## 使い方

```
Kotlin compiler plugin のプロジェクトをセットアップして
この変換は FIR と IR どっちでやるべき？似たことをしている既存プラグインはある？
うちの compiler plugin で Kotlin 2.4.0 をサポートしたい
モジュール横断で @Collectable 付きクラスをコンパイル時に集めたい
```

依頼の内容から、skill が次の 3 つのモードのどれかを選ぶ。

| モード | こんなときに |
|---|---|
| setup | compiler plugin のプロジェクトを新しく作る |
| dev | 設計を相談する、前例を探す、実装をレビューする、サポートする Kotlin バージョンを足す・消す |
| collector | 複数のモジュールにあるアノテーション付きクラスを、コンパイル時に集める仕組みを作る |

## setup: 新しいプロジェクトを作る

同梱の [`scripts/scaffold.sh`](./kotlin-compiler-plugin/scripts/scaffold.sh) が、[`example/`](./kotlin-compiler-plugin/example/) の雛形をコピーし、プロジェクト名・パッケージ・Group ID・Plugin ID に置き換える。
AI はそのあと生成結果をレビューし、ビルドが通ることを確かめる。できるものは次のとおり。

- `compiler-plugin/`: compiler plugin 本体 (FIR + IR extension、`enabled` CLI オプション)
- `gradle-plugin/`: compiler plugin を適用する Gradle plugin
- `runtime/`: Kotlin Multiplatform の API 宣言
- テスト: kctfork と Kotest のユニットテスト、JVM / KMP の integration test、Gradle TestKit の E2E テスト
- `.github/workflows/`: CI と、tag の push で Maven Central に公開する release

手順の詳細は [`references/setup/guide.md`](./kotlin-compiler-plugin/references/setup/guide.md) にある。

## dev: 設計の相談・レビュー・Kotlin バージョンの追加と削除

- **前例を探す**: 30 以上の既存 compiler plugin から、やりたいことに近い実装を探す ([`references/dev/overview.md`](./kotlin-compiler-plugin/references/dev/overview.md))
- **Extension Point を選ぶ**: 要件に合った FIR / IR の Extension Point と、FIR と IR のどちらで処理するかを提案する
- **実装をレビューする**: 確立されたパターンとチェックリストをもとに実装を評価する
- **Kotlin バージョンを足す・消す**: compat module や CI matrix を更新する。テスト基盤が無ければ、同梱の script と workflow をプロジェクトにコピーする

deepwiki MCP があれば、参考にするプラグインの最新のソースコードも読む。
手順の詳細は [`references/dev/guide.md`](./kotlin-compiler-plugin/references/dev/guide.md) にある。

## collector: モジュールをまたいでクラスを集める

[metro](https://github.com/ZacSweers/metro) や [koin-compiler-plugin](https://github.com/InsertKoinIO/koin-compiler-plugin) と同じ hint 関数パターンで、複数のモジュールにあるアノテーション付きクラスをコンパイル時に集める。
KSP ではできない、モジュールをまたいだ収集を扱える。
AI はプロジェクトの種類や集めたいものを聞き、`annotations/`・`compiler-plugin/`・`gradle-plugin/` の 3 モジュールを作る。

```kotlin
@Collectable(tag = "api-handler")
class UserApiHandler : ApiHandler { ... }

// コンパイラが body を生成
@CollectAll(tag = "api-handler")
fun collectApiHandlers(): List<KClass<*>>
```

仕組みは [`references/collector/architecture.md`](./kotlin-compiler-plugin/references/collector/architecture.md) にある。

## 前提条件と制約

- Kotlin 2.3.x 以降 (K2 compiler) が要る。K1 では動かない
- Compiler Plugin API は minor version の間で binary compatible ではない。Kotlin のバージョンを上げたら追従が要る
- Kotlin バージョンの追加・削除には、複数バージョン対応の基盤 (compat module か source set の分離) が要る。無ければ setup モードの guide の Step 4 で入れる
- collector が使う `registerFunctionAsMetadataVisible()` と `referenceFunctions()` は stable ではない。ただし metro と koin の両方が使っている
- deepwiki MCP は任意である

## 関連

- [kitakkun/kotlin-compiler-plugin-skills](https://github.com/kitakkun/kotlin-compiler-plugin-skills) (MIT, kitakkun 作): FIR / IR Extension の API、公式テストインフラ、Gradle 連携、複数バージョン対応をトピック別に扱う guide。この skill は「どの既存プラグインが同じことをしているか」を、kitakkun の guide は「今の API でどう書くか」を受け持つ。内容はコピーせず、リンクで参照する
