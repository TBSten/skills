---
id: usecase-fun-interface
tags: [general]
category: functions
detect: candidate
summary: 1 メソッドだけの UseCase は fun interface にし、Mock は SAM で書く
---

# usecase-fun-interface

- メソッドが 1 つだけの UseCase は `fun interface` にする
- テスト用の Mock / Fake はクラスや `object :` を作らず、SAM 変換で値として書く
- script は `fun` の付かない `interface XxxUseCase` と、UseCase を実装するクラス・`object :` を候補にする。候補を確定するときは、メソッドが 1 つだけか、そのクラスが本番の実装 (`XxxUseCaseImpl` など、依存を持つもの) ではないかを確かめる。本番の実装クラスは指摘しない

```kotlin
// OK
fun interface IsPremiumUserUseCase {
    suspend operator fun invoke(userId: UserId): Boolean
}

val MockIsPremiumUserUseCase = IsPremiumUserUseCase { _ -> false }
```
