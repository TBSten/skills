---
id: no-std-precondition
tags: [general]
category: errors
detect: candidate
summary: 標準の check / require / error を使わない
---

# no-std-precondition

- 標準の `check` / `require` / `error` / `checkNotNull` / `requireNotNull` を使わない。条件を満たさなかったときの挙動 (何を投げるか・どんな文面か) を標準ライブラリに決めさせない。専用の例外を投げるか、早く return する
- プロジェクトがスコープ内で自前定義した `require` (例: `ActionScope` の中の `require`) は使ってよい。script はこれを見分けられないので、呼び先を確かめて自前定義なら指摘から外す
