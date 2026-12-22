# SimpleLoader スキル

[English](./simple-loader.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin/Compose Multiplatform プロジェクトに、非同期データ読み込みの状態を管理するステートマシン (SimpleLoader) を生成する [Claude Code](https://docs.anthropic.com/en/docs/claude-code) スキル。

## クイックスタート

### 1. スキルをインストール:

```bash
gh skill install tbsten/skills simple-loader
```

### 2. AI エージェントに依頼:

```
SimpleLoader を追加して、非同期データ読み込みの状態管理を実装して。
```

スキルはプロジェクト構造を検出し、設定をユーザーに確認してから、SimpleLoader の全ファイルを生成する。

## 特徴

SimpleLoader は、非同期データ読み込みを sealed interface ベースのステートマシンで管理する。初回読み込み (initialLoad) とリフレッシュ (refresh) は、別の状態として明確に区別する。

### 生成ファイル

| ファイル | 説明 | 必須 |
|---|---|---|
| `SimpleLoader.kt` | コアの interface、状態を表す State (sealed interface)、実装 (Impl)、テスト用の FakeSimpleLoader | 必須 |
| `SimpleLoaderFactory.kt` | インスタンス生成用 Factory interface | 必須 |
| `SimpleLoaderExt.kt` | 拡張関数 (`dataOrNull`, `dataOr`, `exceptionOrNull`) | 任意 |
| `SimpleLoaderLogger.kt` | `fun interface` で差し替えられるロギング | 必須 (コアが参照) |
| `IllegalStateTransitionHandler.kt` | 状態遷移が不正なときの扱い (throw/warning/noOp) | 必須 (コアが参照) |
| `SimpleLoaderWithPartialData.kt` | ローディング中に途中経過のデータ (進捗など) を持てるようにする | 任意 |
| UI ヘルパー (`View.kt`, `AnimatedView.kt` など) | Compose UI での状態表示とアニメーション遷移 | 任意 |

### 状態遷移図

```
Initial ──initialLoad()──► InitialLoading ──成功──► Loaded
                                │                      │
                                └──失敗──► InitialError  │
                                                        │
                           Loaded ──refresh()──► RefreshLoading ──成功──► Loaded
                                                     │
                                                     └──失敗──► RefreshError
```

## 利用方法

### ViewModel での利用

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

### Compose UI での状態表示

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

### テストでの利用

```kotlin
val fakeLoader = FakeSimpleLoader<List<String>>(
    coroutineScope = TestScope(),
    state = SimpleLoader.State.Loaded(listOf("item1", "item2")),
)
```

## リポジトリ

このスキルは [TBSten/skills](https://github.com/TBSten/skills) に含まれる。

```
skills/simple-loader/
├── SKILL.md              ← `gh skill install` でインストールされる
├── scripts/install.sh    ← example をパッケージ置換付きでプロジェクトにコピーする
├── example/              ← テンプレートソースファイル
└── references/           ← 利用パターンドキュメント
```
