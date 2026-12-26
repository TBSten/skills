# navigation3-main-tab

[日本語](./navigation3-main-tab.ja.md)

A skill that implements bottom tabs (BottomNavigation) with Navigation 3's `SceneStrategy`, for Kotlin Multiplatform (or Android) + Compose projects.
Switching tabs swaps only the content without rebuilding the Scaffold, and screens without tabs can be drawn full screen without the tab UI.

## Install

```sh
gh skill install tbsten/skills navigation3-main-tab
```

## Usage

```
Implement bottom tabs with Navigation 3.
```

The skill checks the dependencies and the target package, and works out the tab layout (tab names, icons and their Screens) from your instructions or the existing code.
Then [`scripts/install.sh`](./navigation3-main-tab/scripts/install.sh) copies the example files into the project's `maintab/` and `navigation/`, rewriting the package name.

## Difference from the Official Recipe

The official Navigation 3 recipe wraps `NavDisplay` in a top-level `Scaffold`.
As a result every screen is drawn inside the Scaffold, which makes full-screen screens such as immersive players or onboarding hard to implement.

This skill wraps **only tab screens** in the Scaffold. Screens without tabs are drawn by the fallback `SinglePaneSceneStrategy`, so they can go full screen with no special handling.

| Approach | Tab screens | Non-tab screens | Full-screen display |
|---|---|---|---|
| Official recipe (top-level Scaffold) | Wrapped in Scaffold | Wrapped in Scaffold | Requires workarounds |
| This skill (SceneStrategy) | MainTabScene wraps in Scaffold | No Scaffold | Works out of the box |

## How It Works

```
MainTabSceneStrategy  ← Determines MainTab from NavEntry.metadata
    ↓
MainTabScene          ← Fixed key → Scaffold persists across tab switches
    ↓
MainTabScreen         ← Scaffold + NavigationBar
    ↓
NavEntry.Content()    ← Actual tab content (Home, Chat, MyPage, etc.)
```

- Whether a screen is a tab screen is decided by `NavEntry.metadata`, not by the screen type
- Switching tabs replaces the last tab screen on the back stack with the new one (no push), so tab screens do not pile up on the back stack

See [`references/switch-tab-logic.md`](./navigation3-main-tab/references/switch-tab-logic.md) and [`references/screen-tab-mapping.md`](./navigation3-main-tab/references/screen-tab-mapping.md) for details.

## Prerequisites

- Navigation 3 (`androidx.navigation3:navigation3-ui`)
- Lifecycle ViewModel Navigation 3 (`androidx.lifecycle:lifecycle-viewmodel-navigation3`)
- Compose Material3
