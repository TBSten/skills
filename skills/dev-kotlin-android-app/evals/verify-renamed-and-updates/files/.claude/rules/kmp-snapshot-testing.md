---
paths:
  - "**/jvmSnapshotTest/**/*.kt"
  - "core/testing/**/*.kt"
  - "ui/core/testing/**/*.kt"
---

スナップショットテストまたはテスト基盤のコードを変更する際は、必ず以下のテストドキュメントを読んでから作業すること。

- @docs/test/README.md
- @docs/test/snapshot-test.md
- @docs/test/compose-snapshot-test.md

新規テストの骨格は `docs/test/templates/` のテンプレートをコピーして TODO を埋めること
(ゼロから書かない)。

## セットアップ

スナップショットテスト基盤がまだセットアップされていない場合
(convention-kmp-snapshot-testing plugin や core/testing/snapshot モジュールが存在しない場合) は、
`dev-kmp-snapshot-testing` スキルを使ってセットアップすること。

```sh
gh skill install tbsten/skills dev-kmp-snapshot-testing
```

## このプロジェクトでの追記

- snapshot は `composeApp/src/commonTest/snapshots/` に置く
