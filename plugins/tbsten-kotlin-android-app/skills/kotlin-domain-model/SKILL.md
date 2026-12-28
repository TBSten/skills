---
name: kotlin-domain-model
description: >
  Kotlin (JVM / Android / Multiplatform) の domain model を :domain:model モジュールに集めて整理する。
  feature などから参照される真ん中のモジュール :domain:model と、テスト・Compose Preview 用の :domain:model:testing を用意し、
  model ごとに代表値 (Samples の by representative) と property-based testing の生成器 (kotest の Arb を返す ArbFactory) を置く (setup)。
  Arb は KSP で自動生成することもできる (primitive・java.time・enum と sealed の重み指定・value class の map・入れ子の model)。
  model の追加と Samples のひな形作り (add-model)、feature や data に散らばった model の洗い出しと :domain:model への移動 (organize)、
  Samples の抜け・:domain:model の余計な依存の検査 (review) も行う。
  Use when requested: "domain model を整理して", ":domain:model モジュールを作って", "model をモジュールに切り出して",
  "テスト用の fixture を用意して", "Samples を作って", "PBT の generator を作って", "Arb を自動生成したい",
  "model を追加して", "この data class の Samples を書いて", "feature にある model を domain に移して",
  "domain model の置き場所を見直して", "domain model の規約をレビューして".
metadata:
  status: Experimental
  group: Kotlin / Android アプリ開発
  dev-kotlin-android-app: recommended
---

# kotlin-domain-model

頼まれたことに合うモードを 1 つ選び、そのファイル **だけ** を読んで手順に従う。パスは `${CLAUDE_SKILL_DIR}` 基準。

| モード | こういう依頼 | 読むもの |
|---|---|---|
| **setup** | `:domain:model` / `:domain:model:testing` と Samples・ArbFactory の基盤 (KSP を使うなら processor も) と rule を入れる | `references/setup.md` |
| **add-model** | model を足す。既にある model に Samples を足す | `references/add-model.md` |
| **organize** | feature・data などに散らばった model を洗い出し、`:domain:model` に移す | `references/organize.md` |
| **review** | domain model が規約どおりか検査する | `references/review.md` |

- 規約の本文は `references/conventions.md`。setup はこれを `.claude/rules/kotlin-domain-model.md` として入れる。他のモードは各ファイルの指示で読む
- setup が済んでいない (`.claude/rules/kotlin-domain-model.md` が無い) プロジェクトで他のモードを頼まれたら、先に setup を行うか聞く
- `scripts/` の script は読解・書き換え・再実装せず、そのまま実行する
