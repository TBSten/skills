---
name: dev-kotlin-android-app
description: >
  Android アプリを含む Kotlin Multiplatform プロジェクト (Android だけ・Android + iOS・Android + Desktop + Web など) を始め、
  その後も構成を最新に保つ入口の skill。platform を勧め (成果物が Android だけでも、開発のために Desktop と Web の target を足すことを勧める)、
  プロジェクトに要る TBSten の skill と rule (kotlin-style・kotlin-error-handling・snapshot テスト・層構成の rule など) を
  gh skill でプロジェクトに入れ、中身の setup はそれぞれの skill に任せる。
  とりあえず入れておくライブラリ (kotlinx-datetime・Ktor・Coil・Metro・Navigation 3 など) も、最新の安定版を version catalog に書いて依存に足す。
  アプリ共通の Json の設定 (AppJson) を置き、katachi と Konsist を入れて、AppJson を使っているかをテストで見る。
  定期的な構成チェック (verify) では、入れた skill / rule の更新・改名・新しく増えた部品・足りない platform を script で調べて追いつかせる。
  Use when requested: "Android アプリのプロジェクトを始めたい", "KMP でアプリを作り始めたい", "Compose Multiplatform のプロジェクトを立ち上げて",
  "dev-kotlin-android-app の setup", "このアプリに要る skill を入れて", "プロジェクトの構成をチェックして",
  "skill の更新に追いつかせて", "dev-kotlin-android-app の verify", "標準のライブラリを入れて", "AppJson を置いて", "katachi と Konsist を入れて", "start a new Kotlin Multiplatform Android app".
metadata:
  status: Experimental
  group: Kotlin / Android アプリ開発
---

# dev-kotlin-android-app

Android アプリを含む KMP プロジェクトの入口。**何を入れるか** を決めて入れるだけで、入れた skill / rule の中身 (コードの置き方・規約) には立ち入らない。中身はそれぞれの skill の setup に任せる。部品は skill・rule・library (とりあえず入れておくライブラリ)・code (プロジェクトに置く小さな Kotlin のファイル) の 4 種類。

頼まれたことに合うモードを 1 つ選び、そのファイル **だけ** を読んで手順に従う。パスは `${CLAUDE_SKILL_DIR}` 基準。

| モード | こういう依頼 | 読むもの |
|---|---|---|
| **setup** | プロジェクトを始める・まだこの skill で整えていないプロジェクトに要る skill を入れる | `setup/guide.md` |
| **verify** | 構成のチェック・skill の更新に追いつかせる (定期実行もこれ) | `verify/guide.md` |

- `${CLAUDE_SKILL_DIR}/scripts/dev_app.py` は読解・書き換え・再実装せず、そのまま実行する。出力は JSON で、判断に要るものだけが入っている
- 勧める部品の一覧は `assets/catalog.json` (生成物。各 skill / rule の frontmatter と `assets/libraries.json`・`assets/code.json` から作る)、platform の理由・skill の無い穴・ほかの repo の skill (katachi) は `assets/base.json`。どれも script が読むので、AI が開いて読む必要はない
- 選んだ platform・入れた部品・断った部品は `<project>/.claude/dev-kotlin-android-app.json` に記録される。git に入れてチームで共有する
