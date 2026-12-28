---
id: ja-ascii-space
tags: [general]
category: comments
detect: script
summary: 日本語と英数字の間には半角スペースを入れる
---

# ja-ascii-space

- コメント・KDoc・文字列 (テスト名を含む) で、日本語 (ひらがな・カタカナ・漢字) と英数字が隣り合うところには半角スペースを入れる
- script はコメントと文字列だけを見る。識別子は対象外
- 全角の記号・かっこ (`（`・`、` など) と英数字の間は対象外

```kotlin
// NG
// Kotlinのコードで3件だけ返す
"ユーザーIDが空のとき" - { }
// OK
// Kotlin のコードで 3 件だけ返す
"ユーザー ID が空のとき" - { }
```
