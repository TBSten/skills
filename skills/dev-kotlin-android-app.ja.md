# dev-kotlin-android-app

[English](./dev-kotlin-android-app.md)

Android アプリを含む Kotlin Multiplatform プロジェクトを始め、その後も構成を最新に保つ [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。
platform を勧め、プロジェクトに要る TBSten の skill と rule、とりあえず入れておくライブラリを入れる。入れた skill の中身の setup は、それぞれの skill に任せる。

## インストール

プロジェクトの git の root で次を実行し、プロジェクトの `.claude/skills/` に入れる。こうすると、チームの全員と CI が同じ版を使える。

```bash
gh skill install tbsten/skills dev-kotlin-android-app --agent claude-code --scope project
```

`gh skill` は GitHub CLI 2.90 以降のプレビュー機能である。この skill が別の skill を入れるときも `gh skill` を使う。

## 使い方

頼まれた内容から、スキルが 2 つのモードのどちらかを選ぶ。

| モード | 頼み方の例 | すること |
|---|---|---|
| setup | 「Android アプリのプロジェクトを始めたい」「このアプリに要る skill を入れて」「標準のライブラリを入れて」 | platform を決め、要る skill / rule / ライブラリを選んで入れ、各 skill の setup に引き継ぐ |
| verify | 「プロジェクトの構成をチェックして」「skill の更新に追いつかせて」 | 入れた skill / rule の更新と改名、新しく増えた部品、足りない platform を調べ、選んだものを更新・追加する |

プロジェクトを始めるとき、構成を見直したいとき、skill の更新を取り込みたいときに呼ぶ。

```mermaid
flowchart LR
  A[inspect<br/>状態を調べる] --> B[plan<br/>platform と部品の案]
  B --> C[platforms / decline<br/>決めたことを記録]
  C --> D[install<br/>gh skill で入れる]
  D --> E[各 skill の setup]
  F[verify<br/>更新・改名・新しい部品] --> G[update / install]
  G --> E
```

## platform の勧め

成果物が Android だけでも、開発のために Desktop (JVM) と Web (wasmJs) の target を足すことを勧める。

- **Desktop** — Composable を端末やエミュレータなしで、JVM のウィンドウで素早く確かめられる (kotlin-style の PreviewRoot のパネルなど)。snapshot テストや UI テストを CI の Linux で回せる
- **Web** — PR ごとに Web 版をビルドして Artifact や Pages に出せば、レビュアーがブラウザで画面を触れる。Agent が組んだ画面を、ブラウザの自動操作で確かめられる

断った platform はプロジェクトに記録し、verify で再び勧めない。

## 入れる部品

部品は skill・rule・ライブラリの 3 種類。skill と rule の一覧は、各 skill / rule が自分の frontmatter に書いた値から作る。この skill の側に一覧を手で書かないので、新しい skill を足したときに載せ忘れることがない。
ライブラリには frontmatter が無いので、[`assets/libraries.json`](./dev-kotlin-android-app/assets/libraries.json) に手で書く。

| 値 | 意味 | skill / rule (2026-12 時点) | ライブラリ (2026-12 時点) |
|---|---|---|---|
| `always` | 当てはまるプロジェクトには必ず勧める | kotlin-style, kotlin-error-handling, dev-kmp-snapshot-testing, rule kmp-snapshot-testing | kotlinx-datetime, kotlinx-serialization, kotlinx-coroutines, Turbine, Kermit, Ktor client, Coil, DataStore, Metro, detekt, androidx lifecycle, Navigation 3 |
| `recommended` | 勧める (断ってもよい) | feedback-mode, rule kmp-layered-architecture | Arrow (core・fx-coroutines・optics), uri-kmp, kotlinx-collections-immutable |
| `on-demand` | 使う場面が来たら入れる | simple-loader, navigation3-main-tab, kotlin-tuple, kotlin-cartesian-product, pr-fix-loop | Mokkery, Okio, Compose Unstyled, Composables UI |

KMP や Compose が前提の部品は、前提を満たさないプロジェクトには勧めない。

skill がまだ無い要素 (KMP の雛形を作る、Android だけのプロジェクトを KMP にする、Desktop での Compose Hot Reload、PR ごとの Web プレビュー) は、まだ対応していないとユーザーに伝えるだけにする。

## ライブラリの入れ方

script が、各ライブラリの最新の安定版を Maven Central (DataStore は Google Maven) で調べて、次のように入れる。

- `gradle/libs.versions.toml` の `[versions]` `[libraries]` `[plugins]` に書く。同じ座標 (group と artifact) のライブラリや同じ名前の版が既にあれば、それを使う
- module の `plugins { }` の後ろに plugin を足す (Kotlin の plugin より前に置くと落ちる plugin があるため)
- source set ごとの `dependencies { }` に足す。platform ごとのもの (Ktor のエンジンなど) は、プロジェクトにある platform の分だけ入れる。KMP でないプロジェクトは `dependencies { }` に入れる
- 一緒に要るライブラリも先に入れる (Ktor には kotlinx-serialization、Coil には Ktor)
- 足す module の候補が 2 つ以上あるときは、どの module に足すかをユーザーと決める

detekt は 2 系 (まだ alpha) の最新を入れる。設定ファイル `config/detekt/detekt.yml` (Composable 関数と const val を PascalCase で許す) が無ければ作り、KMP でも `./gradlew detekt` で source set ごとの検査が回るようにする。

desugaring の設定や DataStore のファイルの置き場所のように、プロジェクトごとに書き方が違うものは、script が残りの作業として一覧に出し、それを AI が行う。
ライブラリの版を上げるのは、この skill ではなく Renovate や Dependabot に任せる。

kotest は dev-kmp-snapshot-testing が plugin と依存ごと入れるので、ライブラリの一覧には載せない。

## verify で見るもの

| 項目 | 中身 |
|---|---|
| この skill 自身の更新 | 先に更新し、新しい部品の一覧で verify をやり直す |
| skill の更新 | `gh skill update --dry-run` で新しい版があるものを出す |
| rule の変更 | 入れた rule の本文と repo の最新を比べる |
| 改名 | 旧名のまま入っている skill を見つけ、新名を入れる |
| 新しい部品 | 前回の後に増えた `always` / `recommended` の部品 (ライブラリも含む) |
| platform | まだ無い開発用の platform |

`verify --fail-on-actions` は、やることがあると終了コード 3 で終わる。CI で定期的に回し、構成が古くなったことに気づく合図にできる。

## 記録するファイル

`<project>/.claude/dev-kotlin-android-app.json` に、選んだ platform・入れた部品・断った部品を書く。git に入れて共有する。

```json
{
  "platforms": ["android", "desktop", "web"],
  "selected": ["kotlin-error-handling", "kotlin-style"],
  "declined": ["platform:web"]
}
```

## このリポジトリで skill / rule を足すとき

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

## 前提条件・既知の制約

- GitHub CLI 2.90 以降 (`gh skill`)。skill は TBSten/skills の main から入る
- 新規プロジェクトの雛形は、ユーザーが公式の KMP wizard で作る (wizard には script から呼べる API が無い)
- plugin (`/plugin install tbsten-kotlin-android-app@tbsten-skills`) で入れた skill は、更新の確認の対象外である。plugin の更新で最新になる
- 検証状況: `scripts/dev-kotlin-android-app/check/run.sh --online --build` で次を確かめた (CI は [`.github/workflows/dev-kotlin-android-app-check.yml`](../.github/workflows/dev-kotlin-android-app-check.yml))。各 skill の setup への引き継ぎは、まだ実際のプロジェクトで通していない
  - platform の検出・記録・勧め
  - gh skill で実際に skill と rule を入れ、verify が更新を見つけ、update のあとはその更新が出なくなること
  - `--build` で、一覧のライブラリを全部 Compose Multiplatform のプロジェクトに入れ、それぞれを使うコードのビルドとテスト、detekt が通ること (Kotlin 2.5.0・Compose Multiplatform 1.13.0)。確かめたのは JVM の target だけで、Android・iOS・Web の target ではまだ通していない
