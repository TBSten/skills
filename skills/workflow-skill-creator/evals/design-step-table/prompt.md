---
tags: [skill-eval]
max_turns: 15
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

リリース前に毎回やっている「main からの差分のコミットを集めて、それぞれを feat / fix / chore に分類し、CHANGELOG.md に追記して、リリースノートの一言サマリを書く」作業を Claude Code の skill にしたい。
前に agent に手順を書いた skill を作ったら、途中で手順を飛ばしたり script を再実行しなかったりして困った。決まった処理は script にして、判断が要るところだけ agent にさせたい。
まずは作り始める前に、どう分けるか案を出して。
