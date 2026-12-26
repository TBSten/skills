# navigation3-main-tab

[English](./navigation3-main-tab.md)

Navigation 3 の `SceneStrategy` で下タブ (BottomNavigation) を実装するスキル。Kotlin Multiplatform (または Android) + Compose プロジェクト向け。
タブを切り替えても Scaffold を作り直さず、中身だけを入れ替える。タブの無い画面はタブの UI なしで全画面に描ける。

## インストール

```sh
gh skill install tbsten/skills navigation3-main-tab
```

## 使い方

```
Navigation 3 で下タブを実装して
```

スキルは依存と配置先のパッケージを確かめ、タブの構成 (タブ名・アイコン・対応する Screen) をユーザーの指示や既存コードから把握する。
そのうえで [`scripts/install.sh`](./navigation3-main-tab/scripts/install.sh) が example のファイル一式を、パッケージ名を書き換えてプロジェクトの `maintab/` と `navigation/` にコピーする。

## 公式レシピとの違い

Navigation 3 の公式レシピは、トップレベルの `Scaffold` で `NavDisplay` を囲む。
そのため、すべての画面が Scaffold の内側に描かれ、没入型のプレーヤーやオンボーディングのような全画面表示が実装しにくい。

このスキルは**タブ画面だけ**を Scaffold で囲む。タブの無い画面はフォールバックの `SinglePaneSceneStrategy` が描くので、特別な対応なしで全画面にできる。

| アプローチ | タブ画面 | 非タブ画面 | 全画面表示 |
|---|---|---|---|
| 公式レシピ (トップレベル Scaffold) | Scaffold で囲まれる | Scaffold で囲まれる | 回避策が必要 |
| 本スキル (SceneStrategy) | MainTabScene が Scaffold で囲む | Scaffold なし | そのまま可能 |

## 仕組み

```
MainTabSceneStrategy  ← NavEntry.metadata から MainTab を判定
    ↓
MainTabScene          ← 固定 key → タブ切り替え時に Scaffold を維持
    ↓
MainTabScreen         ← Scaffold + NavigationBar
    ↓
NavEntry.Content()    ← 実際のタブコンテンツ (Home, Chat, MyPage 等)
```

- タブ画面かどうかは、画面の型ではなく `NavEntry.metadata` で判定する
- タブを切り替えるときは、バックスタックの最後のタブ画面を新しいタブ画面に置き換える (push しない)。タブ画面がバックスタックに積み重ならない

詳しくは [`references/switch-tab-logic.md`](./navigation3-main-tab/references/switch-tab-logic.md) と [`references/screen-tab-mapping.md`](./navigation3-main-tab/references/screen-tab-mapping.md) を参照。

## 前提条件

- Navigation 3 (`androidx.navigation3:navigation3-ui`)
- Lifecycle ViewModel Navigation 3 (`androidx.lifecycle:lifecycle-viewmodel-navigation3`)
- Compose Material3
