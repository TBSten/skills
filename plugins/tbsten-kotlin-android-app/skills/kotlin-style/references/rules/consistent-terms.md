---
id: consistent-terms
tags: [general]
category: naming
detect: review
summary: 同じ意味の語は 1 つにまとめ、無関係な 2 か所で同じ語を使い回さない
---

# consistent-terms

- 同じ意味の語が混在していたら 1 つにまとめる。例: `isEmphasize` と `isBold` が同じものを指すなら `isBold` にそろえる。読む人は語が違えば別のものだと考える
- 逆に、無関係な 2 か所で同じ語を使い回さない。同じ語を見た人は同じものだと考え、片方を直したときにもう片方も直すべきか迷う
- 差分のレビューでは、新しく出てきた語が既存のコードの語と意味で重なっていないかを `grep` で確かめる
