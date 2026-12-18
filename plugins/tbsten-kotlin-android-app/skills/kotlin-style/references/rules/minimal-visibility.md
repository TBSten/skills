---
id: minimal-visibility
tags: [general]
category: functions
detect: review
summary: 可視性は本当に必要な分だけに絞る。特に constructor
---

# minimal-visibility

- 宣言ごとに必要最小の可視性を選ぶ (`private` → `internal` → 公開)。不用意に公開しない
- `public` / `internal` の宣言を見たら、本当にその範囲から使われるかをかなり注意深く疑う。呼び出し元を探し、要らなければ狭める
- 特に constructor を疑う。公開した constructor は「外から任意の値で作れる」ことを約束してしまい、不変条件を守れなくなる。外で作らせないなら `private constructor` にし、必要ならファクトリ関数を出す
  - script は `public constructor` / `internal constructor` を候補として出す。公開クラスの主 constructor (修飾子なし = 公開) も、差分にあれば同じ目で見る
  - `data class` の constructor を公開すると `copy` でも任意の値を作れる点に注意する
- ライブラリでは `explicitApi()` を有効にして `public` を省略しない。他モジュール専用の公開宣言には `@Internal<Lib>Api`、形が固まっていない公開 API には `@Experimental<Lib>Api` を付ける
