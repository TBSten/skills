---
id: minimal-visibility
tags: [general]
detect: review
summary: 最小の可視性を選ぶ
---

# minimal-visibility

- 宣言ごとに必要最小の可視性を選ぶ (`private` → `internal` → 公開)
- ライブラリでは `explicitApi()` を有効にして `public` を省略しない。他モジュール専用の公開宣言には `@Internal<Lib>Api`、形が固まっていない公開 API には `@Experimental<Lib>Api` を付ける
