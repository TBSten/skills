---
id: state-as-sealed-interface
tags: [general]
category: types
detect: candidate
summary: null と Boolean の組み合わせで状態を表さず、sealed interface にする
---

# state-as-sealed-interface

- 状態を `Boolean` のフラグと nullable なプロパティの組み合わせで表さない。ありえない組み合わせ (読み込み中なのにエラーもある、など) が型の上で作れてしまい、使う側がどの組み合わせを見るべきか迷う。状態ごとに `sealed interface` の要素を作り、その状態でだけ意味のある値をその要素に持たせる
- 見分け方: 同じクラスに `isXxx: Boolean` と `xxx: T?` があり、片方の値でもう片方の意味が変わる。nullable が 2 つ以上あって「どちらか 1 つだけ非 null」になるものも同じ
- script は、同じクラスの constructor に `isXxx: Boolean` と nullable なプロパティが並ぶものを候補 (check) で出す。フラグの値で nullable の意味が変わるなら違反にする
- 互いに独立したフラグ (例: `isFavorite` と、別の意味の `note: String?`) は対象外
- 分岐は `when` で網羅する (`no-else-on-sealed-when`)

```kotlin
// NG
data class ProfileUiState(
    val isLoading: Boolean,
    val profile: Profile?,
    val error: Throwable?,
)

// OK
sealed interface ProfileUiState {
    data object Loading : ProfileUiState
    data class Loaded(val profile: Profile) : ProfileUiState
    data class Failed(val error: Throwable) : ProfileUiState
}
```
