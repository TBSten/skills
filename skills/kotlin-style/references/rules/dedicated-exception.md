---
id: dedicated-exception
tags: [library]
category: errors
detect: review
summary: ライブラリの例外は専用クラス・message を引数にしない
---

# dedicated-exception

- ライブラリが投げる例外は専用のクラスにし、名前は `<ライブラリ名><何が起きたか>Exception` にする。スタックトレースに一般名しか出ないと、利用者は自分とライブラリのどちらが悪いかを切り分けられない
- `message` を引数に取らない。値をプロパティで受け取り、文面は例外クラスの中で組む
- 文面は英語・ASCII のみで、「何が起きたか → なぜだめか → どう直すか」の順に書く。ライブラリ自身の前提が崩れた (バグ) ときは、ライブラリのバグであることと報告先を書く
