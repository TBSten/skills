# navigation3-main-tab

[English](./navigation3-main-tab.md)

Navigation 3 の SceneStrategy を使って下タブ (BottomNavigation) を管理するパターン。Kotlin Multiplatform + Compose プロジェクト向け。

## インストール

```sh
gh skill install tbsten/skills navigation3-main-tab
```

## 概要

Navigation 3 の `SceneStrategy` API で下タブを実装するスキル。
要点は `MainTabScene` の `key` を固定値にすることで、タブを切り替えても Scaffold を破棄せず、中身だけを入れ替える。

## アーキテクチャ

```
MainTabSceneStrategy  ← NavEntry.metadata から MainTab を判定
    ↓
MainTabScene          ← 固定 key → タブ切り替え時に Scaffold を維持
    ↓
MainTabScreen         ← Scaffold + NavigationBar
    ↓
NavEntry.Content()    ← 実際のタブコンテンツ (Home, Chat, MyPage 等)
```

### 主要コンポーネント

| コンポーネント | 役割 |
|---|---|
| `MainTab` | タブ種類を定義する enum |
| `MainTabNavigator` | タブ切り替えのための interface (feature モジュールはこれに依存する) |
| `MainTabScene` | 固定 `key` を持つ `Scene<T>` 実装 |
| `MainTabSceneStrategy` | タブエントリをラップする `SceneStrategy<T>` |
| `MainTabScaffold` | Material3 `NavigationBar` を含む UI |
| `Screen.mainTabOrNull` | Screen ↔ MainTab の双方向マッピング |

### SceneStrategy チェーン

```kotlin
MainTabSceneStrategy<Screen>()       // タブ画面 → MainTabScene
    .then(DialogSceneStrategy())      // ダイアログ画面
    .then(SinglePaneSceneStrategy())  // その他の画面 (フォールバック)
```

### metadata によるタブ判定

タブ画面かどうかは、画面の型ではなく `NavEntry.metadata` で判定する。

```kotlin
entry<Home>(
    metadata = MainTabSceneStrategy.mainTab(MainTab.Home),
) { HomeScreen() }
```

### switchTab: その場で置き換える

タブを切り替えるときは、バックスタックの最後のタブ画面を新しいタブ画面に置き換える (push はしない)。
こうすることで、タブ画面がバックスタックに積み重ならない。

## なぜ公式レシピではなく SceneStrategy を使うのか？

Navigation 3 の公式レシピでは、トップレベルの `Scaffold` で `NavDisplay` を囲み、
`NavigationBar` をナビゲーショングラフの外側に配置する方法が紹介されている。
セットアップは簡単だが、**すべての画面が Scaffold の内側に描画される**という大きなデメリットがある。

そのため、全画面表示が必要な画面 (没入型のメディアプレーヤー、オンボーディング、カメラ画面など) は
実装しにくい。`NavigationBar` と Scaffold の padding が常にあるからである。
表示中のルートに応じてバーを隠す回避策もあるが、コードが複雑になり、
画面遷移のときに表示が乱れることがある。

本スキルの `SceneStrategy` アプローチでは、**タブ画面のみ**を Scaffold でラップする。
非タブ画面はフォールバックの `SinglePaneSceneStrategy` が受け持ち、タブの UI なしで描画される。
そのため全画面表示も特別な対応なしでできる。

| アプローチ | タブ画面 | 非タブ画面 | 全画面表示 |
|---|---|---|---|
| 公式レシピ (トップレベル Scaffold) | Scaffold で囲まれる | Scaffold で囲まれる | 回避策が必要 |
| 本スキル (SceneStrategy) | MainTabScene が Scaffold で囲む | Scaffold なし | そのまま可能 |

## 前提条件

- Navigation 3 (`androidx.navigation3:navigation3-ui`)
- Lifecycle ViewModel Navigation 3 (`androidx.lifecycle:lifecycle-viewmodel-navigation3`)
- Compose Material3

## ファイル一覧

| ファイル | 説明 |
|---|---|
| [`scripts/install.sh`](./navigation3-main-tab/scripts/install.sh) | example のファイル一式を、パッケージ名を書き換えてプロジェクトにコピーする (`--package` / `--dest`) |
| `example/.../maintab/MainTab.kt` | タブ enum |
| `example/.../maintab/MainTabNavigator.kt` | Navigator interface |
| `example/.../maintab/MainTabScene.kt` | Scene 実装 |
| `example/.../maintab/MainTabSceneStrategy.kt` | SceneStrategy 実装 |
| `example/.../maintab/MainTabScaffold.kt` | NavigationBar を含む UI |
| `example/.../maintab/MainTabScreen.kt` | Screen composable |
| `example/.../navigation/Screen.kt` | Screen 定義 + タブマッピング |
| `example/.../navigation/AppNavigation.kt` | NavDisplay 統合 |
| `example/.../navigation/AppNavigator.kt` | バックスタック + switchTab |
| [`references/switch-tab-logic.md`](./navigation3-main-tab/references/switch-tab-logic.md) | switchTab ロジック解説 |
| [`references/screen-tab-mapping.md`](./navigation3-main-tab/references/screen-tab-mapping.md) | Screen ↔ MainTab マッピングガイド |
