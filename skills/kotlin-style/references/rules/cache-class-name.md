---
id: cache-class-name
tags: [general]
category: naming
detect: candidate
summary: cache の実装クラスを XxxCache とだけ名付けず、InMemoryXxxCache・StorageXxxCache のように保存先を名前に入れる
---

# cache-class-name

- cache の実装クラスを `UserCache` のように `Cache` とだけ名付けない。`Cache` は意味が広すぎて、アプリを終了したら消えるのか、端末に残るのかが名前から分からない
- どこに保存するかを名前に入れる
  - メモリに持つ → `InMemoryUserCache`
  - 端末のストレージに残す → `StorageUserCache`。`DiskUserCache`・`DatabaseUserCache` のように、より具体的な保存先でもよい
- `UserCacheImpl`・`DefaultUserCache`・`LruUserCache`・`LocalUserCache` も、保存先が分からないので同じく直す
- interface は保存先を隠すためのものなので、`UserCache` のままでよい。保存先を書くのは実装のほうである
- script は、名前が `Cache` (または `CacheImpl`・`CacheManager`・`CacheStore`・`CacheDataSource`) で終わる class / object のうち、`InMemory`・`Storage`・`Disk`・`Database` などの保存先の語が無いものを候補として出す。abstract / sealed / data などの class と、`Fake`・`NoOp` などで始まる名前は出さない
- 候補の確かめ方: 名前を読んだだけで保存先が決まらなければ違反。`RoomUserCache` のように、script が知らない語で保存先が分かるものは違反にしない。直し方には、実装を読んで実際の保存先を入れた名前を書く

```kotlin
interface UserCache {
    fun find(id: UserId): User?
}

// 🆖
class UserCacheImpl : UserCache {
    private val users = mutableMapOf<UserId, User>()
}

// 🆗
class InMemoryUserCache : UserCache {
    private val users = mutableMapOf<UserId, User>()
}
```
