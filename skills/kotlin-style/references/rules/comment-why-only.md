---
id: comment-why-only
tags: [general]
detect: review
summary: コメントは英語で、「なぜそうしたか」を書く
---

# comment-why-only

- コメントは英語で書く
- コメントには「なぜそうしたか」を書く。「何をするか」「何もしない」だけのコメントは、コードを読めば分かるので書かない。理由が無いならコメントごと消す
- 次のものには、なぜを書いたコメントを付ける。書いていないと、読む人が「不要」と思って消したり、普通の書き方に直したりしてしまう
  - 回避策 (ライブラリや OS の不具合・癖への対処)。可能なら issue の URL も書く
  - 早期 return (なぜここで抜けてよいのか)
  - 普通とは違う API の選び方 (よく使うほうを使わない理由)
  - 初期化や呼び出しの順番に意味があるところ
  - 何もしない分岐・空のラムダ (`empty-lambda-reason`)
- 次の行が何をするか・名前から分かる役割は書かない
- メソッドの説明はメソッドの KDoc に書く (`kdoc-writing`)

```kotlin
// NG: 何をするかしか書いていない
// Return if the list is empty
if (items.isEmpty()) return

// OK: なぜを書く
// An empty list means the first load has not finished; the loading UI is shown elsewhere.
if (items.isEmpty()) return
```
