---
id: launched-effect-without-suspend
tags: [compose]
category: compose
detect: candidate
summary: suspend しないなら LaunchedEffect を使わない
---

# launched-effect-without-suspend

- `LaunchedEffect` の中で suspend しないなら `LaunchedEffect` を使わない。Composition 後に一度走らせたいだけなら `SideEffect`、後片付けが要るなら `DisposableEffect`、イベントで走らせるならイベントのコールバックで呼ぶ
- script は既知の suspend 呼び出しが 1 つも無いものを候補にする。候補を確定するときは、中の呼び出しが suspend 関数でないことを確かめる
