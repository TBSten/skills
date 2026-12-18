---
id: no-not-null-assertion
tags: [general]
category: types
detect: script
summary: !! を使わない
---

# no-not-null-assertion

- `!!` を使わない。null にならない理由があるなら型で表す。無いなら `?: return` / `?: throw <専用の例外>` で扱う
