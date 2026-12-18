---
id: context-parameters
tags: [general]
category: functions
detect: review
summary: 引き回す依存は context parameters で渡す
---

# context-parameters

- 何層も引き回す依存 (logger・options など) は context parameters で渡し、各層は必要な能力だけを宣言する。呼び出しごとに変わる値は普通の引数にする
