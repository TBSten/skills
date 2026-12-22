# navigation3-main-tab

[日本語](./navigation3-main-tab.ja.md)

A pattern for managing bottom tabs (BottomNavigation) with Navigation 3's SceneStrategy, for Kotlin Multiplatform + Compose projects.

## Install

```sh
gh skill install tbsten/skills navigation3-main-tab
```

## Overview

This skill implements a bottom tab navigation pattern that leverages Navigation 3's `SceneStrategy` API. The key insight is using a custom `Scene` with a **fixed key** to preserve the tab scaffold across tab switches, while only swapping the inner content.

## Architecture

```
MainTabSceneStrategy  ← Checks NavEntry.metadata for MainTab
    ↓
MainTabScene          ← Fixed key → preserves Scaffold across tab switches
    ↓
MainTabScreen         ← Scaffold + NavigationBar
    ↓
NavEntry.Content()    ← Actual tab content (Home, Chat, MyPage, etc.)
```

### Key Components

| Component | Role |
|---|---|
| `MainTab` | Enum defining available tabs |
| `MainTabNavigator` | Interface for tab switching (feature modules depend on it) |
| `MainTabScene` | `Scene<T>` implementation with fixed `key` |
| `MainTabSceneStrategy` | `SceneStrategy<T>` that wraps tab entries |
| `MainTabScaffold` | UI with Material3 `NavigationBar` |
| `Screen.mainTabOrNull` | Bidirectional Screen ↔ MainTab mapping |

### SceneStrategy Chain

```kotlin
MainTabSceneStrategy<Screen>()       // Tab screens → MainTabScene
    .then(DialogSceneStrategy())      // Dialog screens
    .then(SinglePaneSceneStrategy())  // All other screens (fallback)
```

### Tab Detection via Metadata

Whether a screen is a tab screen is decided by `NavEntry.metadata`, not by the screen's type.

```kotlin
entry<Home>(
    metadata = MainTabSceneStrategy.mainTab(MainTab.Home),
) { HomeScreen() }
```

This decouples the tab strategy from specific screen types.

### switchTab: In-Place Replacement

Switching tabs replaces the last tab screen in the backstack with the new tab screen instead of pushing.
This keeps tab screens from piling up in the backstack.

## Why SceneStrategy instead of the official recipe?

The official Navigation 3 recipe for bottom tabs uses a top-level `Scaffold` that wraps `NavDisplay`,
placing the `NavigationBar` outside of the navigation graph. While simpler to set up, this approach
has a significant drawback: **every screen is rendered inside the Scaffold**, including non-tab screens.

This means full-screen experiences (e.g., immersive media players, onboarding flows, camera screens)
become difficult to implement because the `NavigationBar` and Scaffold padding are always present.
Hiding the bar based on the current route is a possible workaround, but it adds complexity and
can cause visual glitches during transitions.

The `SceneStrategy` approach in this skill solves this by **only wrapping tab screens** with the Scaffold.
Non-tab screens are handled by the fallback `SinglePaneSceneStrategy` and are rendered without any tab UI.
Full-screen displays therefore need no special handling.

| Approach | Tab screens | Non-tab screens | Full-screen support |
|---|---|---|---|
| Official recipe (top-level Scaffold) | Scaffold wraps all | Scaffold wraps all | Requires workarounds |
| This skill (SceneStrategy) | MainTabScene wraps them in a Scaffold | No Scaffold | Works naturally |

## Prerequisites

- Navigation 3 (`androidx.navigation3:navigation3-ui`)
- Lifecycle ViewModel Navigation 3 (`androidx.lifecycle:lifecycle-viewmodel-navigation3`)
- Compose Material3

## Files

| File | Description |
|---|---|
| [`scripts/install.sh`](./navigation3-main-tab/scripts/install.sh) | Copies the example files into your project, rewriting the package name (`--package` / `--dest`) |
| `example/.../maintab/MainTab.kt` | Tab enum |
| `example/.../maintab/MainTabNavigator.kt` | Navigator interface |
| `example/.../maintab/MainTabScene.kt` | Scene implementation |
| `example/.../maintab/MainTabSceneStrategy.kt` | SceneStrategy implementation |
| `example/.../maintab/MainTabScaffold.kt` | UI with NavigationBar |
| `example/.../maintab/MainTabScreen.kt` | Screen composable |
| `example/.../navigation/Screen.kt` | Screen definitions + tab mapping |
| `example/.../navigation/AppNavigation.kt` | NavDisplay integration |
| `example/.../navigation/AppNavigator.kt` | Backstack + switchTab |
| [`references/switch-tab-logic.md`](./navigation3-main-tab/references/switch-tab-logic.md) | switchTab logic explanation |
| [`references/screen-tab-mapping.md`](./navigation3-main-tab/references/screen-tab-mapping.md) | Screen ↔ MainTab mapping guide |
