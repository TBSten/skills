---
id: kotest-free-spec
tags: [test]
category: test
detect: review
summary: テストは kotest FreeSpec、日本語の名前、連番なし
---

# kotest-free-spec

- テストは kotest の `FreeSpec` で書き、アサーションは kotest の matcher を使う。合理的な理由 (既存プロジェクトが別の仕組みで統一されている等) が無い限り逸れない
- テスト名は日本語で「何を保証するか」を書く (「〇〇のとき △△ になる」)。手順ではなく振る舞いを書く
- テスト名・関数名・ファイル名に連番 (`01`・`case1`) を付けない
- 新しいテストを足したら、一度わざと実装を壊して落ちることを確かめる
