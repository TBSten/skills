# simple-loader

[English](./simple-loader.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin/Compose Multiplatform プロジェクトに、非同期データ読み込みの状態を管理するステートマシン (SimpleLoader) を生成する [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。
初回読み込み (initialLoad) とリフレッシュ (refresh) を別の状態として区別する。

## インストール

```bash
gh skill install tbsten/skills simple-loader
```

## 使い方

AI エージェントに次のように頼む。

```
SimpleLoader を追加して、非同期データ読み込みの状態管理を実装して。
```

スキルはプロジェクト構造を調べ、置き場所・パッケージ名・生成するファイルを確認してから生成する。

## 生成されるもの

| ファイル | 説明 | 必須 |
|---|---|---|
| `SimpleLoader.kt` | コアの interface、状態を表す State (sealed interface)、実装 (Impl)、テスト用の FakeSimpleLoader | 必須 |
| `SimpleLoaderFactory.kt` | インスタンス生成用 Factory interface | 必須 |
| `SimpleLoaderLogger.kt` | `fun interface` で差し替えられるロギング | 必須 (コアが参照) |
| `IllegalStateTransitionHandler.kt` | 状態遷移が不正なときの扱い (throw/warning/noOp) | 必須 (コアが参照) |
| `SimpleLoaderExt.kt` | 拡張関数 (`dataOrNull`, `dataOr`, `exceptionOrNull`) | 任意 |
| `SimpleLoaderWithPartialData.kt` | ローディング中に途中経過のデータ (進捗など) を持てるようにする | 任意 |
| UI ヘルパー (`View.kt`, `AnimatedView.kt` など) | Compose UI での状態表示とアニメーション遷移 | 任意 |

状態は次のように遷移する。

```
Initial ──initialLoad()──► InitialLoading ──成功──► Loaded
                                │                      │
                                └──失敗──► InitialError  │
                                                        │
                           Loaded ──refresh()──► RefreshLoading ──成功──► Loaded
                                                     │
                                                     └──失敗──► RefreshError
```

## 生成したコードの使い方

ViewModel で Loader を持ち、初回読み込みとリフレッシュを呼ぶ。

```kotlin
typealias ItemListLoader = SimpleLoader<List<Item>>

class HomeViewModel(
    private val itemListLoader: ItemListLoader,
) : ViewModel(itemListLoader) {
    val loadItemListState by itemListLoader::state

    init { itemListLoader.initialLoad() }
    fun refresh() = itemListLoader.refresh()
}
```

Compose UI では `AnimatedView` で状態ごとの表示を切り替える。

```kotlin
@Composable
fun HomeScreen(viewModel: HomeViewModel) {
    val state by viewModel.loadItemListState.collectAsStateWithLifecycle()

    state.AnimatedView(
        onInitialErrorRefresh = viewModel::refresh,
        initialLoading = { SkeletonView() },
    ) { state ->
        ItemListView(
            itemList = state.data,
            isRefreshLoading = isRefreshLoading,
        )
    }
}
```

テストでは `FakeSimpleLoader` に好きな状態を持たせる。

```kotlin
val fakeLoader = FakeSimpleLoader<List<String>>(
    coroutineScope = TestScope(),
    state = SimpleLoader.State.Loaded(listOf("item1", "item2")),
)
```

ほかの使い方は [`references/usage-patterns.md`](./simple-loader/references/usage-patterns.md) にある。

## 前提条件

- Kotlin / KMP プロジェクト。UI ヘルパーを使うなら Compose Multiplatform も要る
