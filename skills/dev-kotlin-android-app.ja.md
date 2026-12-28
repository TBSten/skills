# dev-kotlin-android-app

[English](./dev-kotlin-android-app.md)

Android アプリを含む Kotlin Multiplatform プロジェクトを始め、その後も構成を最新に保つ [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。
platform を勧め、プロジェクトに要る TBSten の skill と rule、とりあえず入れておくライブラリ、アプリ共通の Json の設定 (`AppJson`) を入れる。入れた skill の中身の setup は、それぞれの skill に任せる。

## インストール

プロジェクトの git の root で次を実行し、プロジェクトの `.claude/skills/` に入れる。こうすると、チームの全員と CI が同じ版を使える。

```bash
gh skill install tbsten/skills dev-kotlin-android-app --agent claude-code --scope project
```

`gh skill` は GitHub CLI 2.90 以降のプレビュー機能である。

## 使い方

頼まれた内容から、スキルが 2 つのモードのどちらかを選ぶ。プロジェクトを始めるとき、構成を見直したいとき、skill の更新を取り込みたいときに呼ぶ。

| モード | 頼み方の例 | すること |
|---|---|---|
| setup | 「Android アプリのプロジェクトを始めたい」「このアプリに要る skill を入れて」「標準のライブラリを入れて」「AppJson を置いて」 | platform を決め、要る skill / rule / ライブラリ / コードを選んで入れ、各 skill の setup に引き継ぐ |
| verify | 「プロジェクトの構成をチェックして」「skill の更新に追いつかせて」 | 入れた skill / rule の更新と改名、新しく増えた部品、足りない platform、katachi コマンドの版を調べ、選んだものを更新・追加する |

## 何をするか

### platform の勧め

成果物が Android だけでも、開発のために Desktop (JVM) と Web (wasmJs) の target を足すことを勧める。

- **Desktop** — Composable を端末やエミュレータなしで素早く確かめられる。snapshot テストや UI テストを CI の Linux で回せる
- **Web** — PR ごとに Web 版を出せば、レビュアーがブラウザで画面を触れる。Agent が組んだ画面を、ブラウザの自動操作で確かめられる

断った platform はプロジェクトに記録し、verify で再び勧めない。

### 入れる部品

部品は skill・rule・ライブラリ・コードの 4 種類で、次の 3 段階で勧める。KMP や Compose が前提の部品は、前提を満たさないプロジェクトには勧めない。

| 値 | 意味 | skill / rule (2026-12 時点) | ライブラリ・コード (2026-12 時点) |
|---|---|---|---|
| `always` | 当てはまるプロジェクトには必ず勧める | kotlin-style, kotlin-error-handling, dev-kmp-snapshot-testing, katachi, rule kmp-snapshot-testing | kotlinx-datetime, kotlinx-serialization, kotlinx-coroutines, Turbine, Kermit, Ktor client, Coil, DataStore, Metro, detekt, androidx lifecycle, Navigation 3, Konsist, `AppJson`, `AppJson` を使っているかのテスト |
| `recommended` | 勧める (断ってもよい) | feedback-mode, rule kmp-layered-architecture | Arrow (core・fx-coroutines・optics), uri-kmp, kotlinx-collections-immutable |
| `on-demand` | 使う場面が来たら入れる | simple-loader, navigation3-main-tab, kotlin-tuple, kotlin-cartesian-product, pr-fix-loop | Mokkery, Okio, Compose Unstyled, Composables UI |

ライブラリは、script が最新の安定版を調べて `gradle/libs.versions.toml` と各 module の `build.gradle.kts` に書く。
desugaring の設定のようにプロジェクトごとに書き方が違うものは、script が残りの作業として一覧に出し、AI が行う。
ライブラリの版を上げるのは、この skill ではなく Renovate や Dependabot に任せる。

### `AppJson`

アプリで使う `Json` を 1 つに決め、`<アプリの package>.json` に [`AppJson.kt`](./dev-kotlin-android-app/assets/kotlin/AppJson.kt) を置く。

| 設定 | 理由 |
|---|---|
| `ignoreUnknownKeys = true` | サーバーが項目を足しても、公開済みのアプリが落ちない |
| `coerceInputValues = true` | 知らない enum の値や、null を許さない項目への null を、既定値で読む |
| `explicitNulls = false` | 無い項目は null として読み、null の項目は書かない |
| `encodeDefaults = true` | 既定値のままの項目も書く。ライブラリの既定では省かれ、送ったつもりの値が届かない |
| `exceptionsWithDebugInfo = false` | 例外のメッセージに JSON の中身を載せず、ログに個人情報を残さない |

serializer を自分で持たない型は、[`AppSerializersModule.kt`](./dev-kotlin-android-app/assets/kotlin/AppSerializersModule.kt) に登録する。script が、入っているライブラリに合わせて足す。

- **Arrow** — `ArrowModule` を登録し、依存 (`arrow-core-serialization`) も足す
- **kotlinx-collections-immutable** — ライブラリに serializer が無いので、[`ImmutableCollectionsModule.kt`](./dev-kotlin-android-app/assets/kotlin/ImmutableCollectionsModule.kt) を置いて登録する
- **kotlinx-datetime・`kotlin.time`・`Uuid`・uri-kmp** — 型が自分で serializer を持つので、登録しなくてよい。`TimeZone` だけは意図的に持たないので、`id` を String で持つ

登録した型を使うプロパティには `@Contextual` を付ける。一部だけ設定を変えたいときは `Json(AppJson) { explicitNulls = true }` のように、`AppJson` を元に作る。

### katachi と Konsist

[katachi](https://tbsten.github.io/katachi/ja/) は、どこに何のファイルを置くかを Kotlin で定義し、テストで確かめる道具である。[Konsist](https://docs.konsist.lemonappdev.com/) は、コードの書き方の決まりをテストにする道具である。

- **katachi の Agent skill** — TBSten/katachi から入れ、setup (検査用の module `:architecture-test` と定義を作る) はその skill に任せる。ほかの skill が置くファイルも検査の対象になるので、setup は最後に行う
- **katachi コマンド** — 端末に入っているか、最新かを調べる。無い・古いときは、`brew install tbsten/tap/katachi` か `brew upgrade katachi` を実行するよう伝える
- **`AppJsonUsageTest`** — ライブラリ標準の `Json` や、Ktor の引数の無い `json()` を使っている行を挙げて落ちる Konsist のテストである

`AppJsonUsageTest` は `:architecture-test` に置く。module ができるまでは「待っている部品」として残り、katachi の setup のあとで置く。katachi を断ったプロジェクトでは、Konsist だけの module `:konsist-test` を作って置く。

型として書いた `Json` (`class Api(private val json: Json)` など) と、`Json(AppJson) { }` は使ってよい。

<details>
<summary>このリポジトリに skill / rule / ライブラリ / コードを足すとき</summary>

group が「Kotlin / Android アプリ開発」の skill / rule は、frontmatter に `dev-kotlin-android-app` の値を必ず書く (勧めないなら `none`)。ほかのグループの skill / rule は、書いたものだけが載る。

```yaml
metadata:
  status: Experimental
  group: Kotlin / Android アプリ開発
  dev-kotlin-android-app: always
  dev-kotlin-android-app-requires: kmp compose
```

- [`scripts/marketplace/generate.sh`](../scripts/marketplace/generate.sh) を回すと、部品の一覧 ([`skills/dev-kotlin-android-app/assets/catalog.json`](../skills/dev-kotlin-android-app/assets/catalog.json)) も作り直す
- 値の書き忘れと、一覧から消えた ID の記録漏れは CI が弾く。消えた ID は、改名なら [`assets/base.json`](./dev-kotlin-android-app/assets/base.json) の `renames` に、外したなら `removed` に書く
- ライブラリを足すときは [`assets/libraries.json`](./dev-kotlin-android-app/assets/libraries.json) に書き、[`scripts/dev-kotlin-android-app/check/library-build/`](../scripts/dev-kotlin-android-app/check/library-build/) のテストにそのライブラリを使うコードを足す
- プロジェクトに置く Kotlin のコードは [`assets/code.json`](./dev-kotlin-android-app/assets/code.json) に書く。ほかの repo の skill は [`assets/base.json`](./dev-kotlin-android-app/assets/base.json) の `externalSkills` に書く

</details>

### verify で見るもの

| 項目 | 中身 |
|---|---|
| この skill 自身の更新 | 先に更新し、新しい部品の一覧で verify をやり直す |
| skill の更新 | 新しい版があるものを出す |
| rule の変更 | 入れた rule の本文と repo の最新を比べる |
| 改名 | 旧名のまま入っている skill を見つけ、新名を入れる |
| 新しい部品 | 前回の後に増えた `always` / `recommended` の部品 (ライブラリとコードも含む) |
| katachi コマンド | 端末に無い、または最新より古い (CI では見ない) |
| 待っている部品 | `:architecture-test` ができるのを待っている Konsist のテスト |
| serializer の登録漏れ | あとから入れたライブラリの serializer が `AppSerializersModule` に無い |
| platform | まだ無い開発用の platform |

`verify --fail-on-actions` は、やることがあると終了コード 3 で終わる。CI で定期的に回し、構成が古くなったことに気づく合図にできる。

### 記録するファイル

`<project>/.claude/dev-kotlin-android-app.json` に、選んだ platform・入れた部品・断った部品を書く。git に入れて共有する。

```json
{
  "platforms": ["android", "desktop", "web"],
  "selected": ["kotlin-error-handling", "kotlin-style"],
  "declined": ["platform:web"]
}
```

## 前提条件・既知の制約

- GitHub CLI 2.90 以降 (`gh skill`) が要る。skill は TBSten/skills の main から入る
- 新規プロジェクトの雛形は、ユーザーが公式の KMP wizard で作る (wizard には script から呼べる API が無い)
- skill がまだ無い要素 (KMP の雛形を作る、Android だけのプロジェクトを KMP にする、Desktop での Compose Hot Reload、PR ごとの Web プレビュー) は、まだ対応していないとユーザーに伝えるだけにする
- plugin (`/plugin install tbsten-kotlin-android-app@tbsten-skills`) で入れた skill は、更新の確認の対象外である。plugin の更新で最新になる
- 一覧のライブラリのビルドとテストは、Compose Multiplatform のプロジェクトの JVM の target で確かめた (Kotlin 2.5.0・Compose Multiplatform 1.13.0)。Android・iOS・Web の target ではまだ通していない
- `AppJson` の一式は、Android・iOS・Web (wasmJs) の target でもコンパイルを確かめた。テストは JVM だけで回した
- `AppJsonUsageTest` は、コードの文字列を読んで `Json` を探す。別名の変数に入れて使い回すような書き方は見つけられない
- 各 skill の setup への引き継ぎは、まだ実際のプロジェクトで通していない
