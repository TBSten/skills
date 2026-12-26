# simple-loader

[日本語](./simple-loader.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that generates a state machine (SimpleLoader) for async data loading in Kotlin/Compose Multiplatform projects.
It keeps the initial load (initialLoad) and refresh (refresh) as separate states.

## Install

```bash
gh skill install tbsten/skills simple-loader
```

## Usage

Ask your AI agent:

```
Add SimpleLoader to this project for async data loading state management.
```

The skill inspects your project structure, confirms the location, package name, and files to generate, and then generates them.

## What gets generated

| File | Description | Required |
|---|---|---|
| `SimpleLoader.kt` | Core interface, the State sealed interface, the implementation (Impl), FakeSimpleLoader for tests | Required |
| `SimpleLoaderFactory.kt` | Factory interface for creating instances | Required |
| `SimpleLoaderLogger.kt` | Logging you can swap out via `fun interface` | Required (referenced by core) |
| `IllegalStateTransitionHandler.kt` | How to handle illegal state transitions (throw/warning/noOp) | Required (referenced by core) |
| `SimpleLoaderExt.kt` | Extension functions (`dataOrNull`, `dataOr`, `exceptionOrNull`) | Optional |
| `SimpleLoaderWithPartialData.kt` | Lets the loading state carry partial data (e.g., progress) | Optional |
| UI helpers (`View.kt`, `AnimatedView.kt`, etc.) | Compose UI state rendering with animations | Optional |

States transition as follows.

```
Initial ──initialLoad()──► InitialLoading ──success──► Loaded
                                │                        │
                                └──failure──► InitialError │
                                                          │
                           Loaded ──refresh()──► RefreshLoading ──success──► Loaded
                                                       │
                                                       └──failure──► RefreshError
```

## Using the generated code

Hold the loader in a ViewModel and call the initial load and refresh.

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

In Compose UI, `AnimatedView` switches the view for each state.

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

In tests, give `FakeSimpleLoader` whatever state you need.

```kotlin
val fakeLoader = FakeSimpleLoader<List<String>>(
    coroutineScope = TestScope(),
    state = SimpleLoader.State.Loaded(listOf("item1", "item2")),
)
```

More patterns are in [`references/usage-patterns.md`](./simple-loader/references/usage-patterns.md).

## Prerequisites

- A Kotlin / KMP project. The UI helpers also need Compose Multiplatform
