---
id: let-null-check
tags: [general]
category: types
detect: candidate
summary: null チェックは基本 if で書き、?.let { } ?: run { } を使わない
---

# let-null-check

- null チェックは基本的に `if (x != null)` で書く。文として置いた `x?.let { ... }` は `if` に直す
- `?.let { } ?: run { }` で if / else の代わりをしない。読みにくいうえ、`let` の結果が null だと `run` 側も動く (script は error で出す)
- 対象外: 値を返す式の途中の `?.let` (`val name = user?.let(::displayName)`)、関数参照を渡す形 (`prefer-function-reference`)、`find { }?.let { }` (`no-crashing-collection-api`)
- 候補の確かめ方: その `?.let` の結果を使っていない (文として置いている) なら違反

```kotlin
// NG
user?.let { showProfile(user = it) }
user?.let { showProfile(user = it) } ?: run { showEmpty() }
// OK
if (user != null) {
    showProfile(user = user)
} else {
    showEmpty()
}
```
