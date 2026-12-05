package me.tbsten.previewrootcheck.preview

import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import kotlin.test.Test
import org.junit.runner.RunWith

enum class Mode { Light, Dark, System }

data class User(val name: String)

@OptIn(ExperimentalTestApi::class)
@RunWith(UiTestRunner::class)
class PreviewRootTest {
    @Test
    fun staticPreviewShowsDefaultsAndFoldedPanel() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "text", value = stringParameter(default = "Click me"))
                Shown(tag = "enabled", value = booleanParameter(name = "enabled"))
            }
        }
        assertShown(tag = "text", value = "Click me")
        assertShown(tag = "enabled", value = true)
        onNodeWithText(text = "▶ Preview controls").assertIsDisplayed()
        onAllNodesWithText(text = "Reset").assertCountEquals(expectedSize = 0)
    }

    @Test
    fun positionalDefaultWithHintsAsInTheOriginalSketch() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(
                    tag = "text",
                    value = stringParameter(
                        "Click me",
                        hints = listOf(
                            "Big" to "abcdefghijklmnopqrstuvwxyz".repeat(10),
                        ),
                    ),
                )
            }
        }
        openPanel()
        hint(name = "text", label = "Big").click()
        assertShown(tag = "text", value = "abcdefghijklmnopqrstuvwxyz".repeat(10))
        hint(name = "text", label = "Empty").click()
        assertShown(tag = "text", value = "")
        hint(name = "text", label = "Default").click()
        assertShown(tag = "text", value = "Click me")
    }

    @Test
    fun typingAndSwitchingChangeTheContent() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "text", value = stringParameter(default = "Click me"))
                Shown(tag = "enabled", value = booleanParameter(name = "enabled"))
            }
        }
        openPanel()
        type(name = "text", text = "Bye")
        assertShown(tag = "text", value = "Bye")
        toggle(name = "enabled")
        assertShown(tag = "enabled", value = false)
        onNodeWithText(text = "Reset").click()
        assertShown(tag = "text", value = "Click me")
        assertShown(tag = "enabled", value = true)
    }

    @Test
    fun eventsAreShownInTheHeaderAndCounted() = runUiTest {
        setContent {
            PreviewRoot {
                Tap(label = "tap", onClick = event(name = "onClick"))
                val onPick = valueEvent<Int>(name = "onPick")
                Tap(label = "pick", onClick = { onPick(3) })
                Tap(label = "move", onClick = { logEvent(event = "onMove(1, 2)") })
            }
        }
        onNodeWithText(text = "tap").click()
        onNodeWithText(text = "▶ Preview controls · onClick ×1").assertIsDisplayed()
        onNodeWithText(text = "tap").click()
        onNodeWithText(text = "▶ Preview controls · onClick ×2").assertIsDisplayed()
        onNodeWithText(text = "pick").click()
        onNodeWithText(text = "▶ Preview controls · onPick(3) ×1").assertIsDisplayed()
        onNodeWithText(text = "move").click()
        onNodeWithText(text = "▶ Preview controls · onMove(1, 2) ×1").click()
        onNodeWithText(text = "onPick(3)").assertExists()
        onNodeWithText(text = "Reset").click()
        onNodeWithText(text = "▼ Preview controls").assertIsDisplayed()
    }

    @Test
    fun callbacksWithArgumentsShowTheirArguments() = runUiTest {
        setContent {
            PreviewRoot {
                Mover(
                    onMove = valueEvent2(name = "onMove"),
                    onResize = valueEvent3(name = "onResize"),
                )
            }
        }
        onNodeWithText(text = "move").click()
        onNodeWithText(text = "▶ Preview controls · onMove(1, 2) ×1").assertIsDisplayed()
        onNodeWithText(text = "resize").click()
        onNodeWithText(text = "▶ Preview controls · onResize(3, 4, true) ×1").assertIsDisplayed()
    }

    @Test
    fun anEventCanAlsoRunItsOwnLambda() = runUiTest {
        setContent {
            PreviewRoot {
                var taps by remember { mutableStateOf(value = 0) }
                var picked by remember { mutableStateOf(value = "") }
                var moved by remember { mutableStateOf(value = "") }
                Tap(label = "tap", onClick = event(name = "onClick") { taps++ })
                Picker(onPick = valueEvent(name = "onPick") { picked = it })
                Mover(
                    onMove = valueEvent2(name = "onMove") { from, to -> moved = "$from>$to" },
                    onResize = valueEvent3(name = "onResize") { width, height, animate -> moved = "$width,$height,$animate" },
                )
                Shown(tag = "taps", value = taps)
                Shown(tag = "picked", value = picked)
                Shown(tag = "moved", value = moved)
            }
        }
        onNodeWithText(text = "tap").click()
        assertShown(tag = "taps", value = 1)
        onNodeWithText(text = "▶ Preview controls · onClick ×1").assertIsDisplayed()
        onNodeWithText(text = "pick").click()
        assertShown(tag = "picked", value = "apple")
        onNodeWithText(text = "▶ Preview controls · onPick(apple) ×1").assertIsDisplayed()
        onNodeWithText(text = "move").click()
        assertShown(tag = "moved", value = "1>2")
        onNodeWithText(text = "resize").click()
        assertShown(tag = "moved", value = "3,4,true")
    }

    @Test
    fun nullableStartsFromNullAndRemembersTheLastValue() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "badge", value = stringParameter.nullable(name = "badge"))
                Shown(tag = "label", value = stringParameter.nullable(default = "New", name = "label"))
            }
        }
        assertShown(tag = "badge", value = null)
        assertShown(tag = "label", value = "New")
        openPanel()
        hint(name = "badge", label = "not null").click()
        assertShown(tag = "badge", value = "")
        type(name = "badge", text = "3")
        assertShown(tag = "badge", value = "3")
        hint(name = "badge", label = "null").click()
        assertShown(tag = "badge", value = null)
        hint(name = "badge", label = "not null").click()
        assertShown(tag = "badge", value = "3")
        hint(name = "label", label = "null").click()
        assertShown(tag = "label", value = null)
        hint(name = "label", label = "Long").click()
        onNodeWithText(text = "Reset").click()
        assertShown(tag = "badge", value = null)
        assertShown(tag = "label", value = "New")
    }

    @Test
    fun stateIsSharedByTheContentAndThePanel() = runUiTest {
        setContent {
            PreviewRoot {
                val query = stringParameter.state(name = "query")
                Shown(tag = "query", value = query.value)
                Tap(label = "append", onClick = { query.value += "!" })
                val checked = booleanParameter.state(default = false, name = "checked")
                Shown(tag = "checked", value = checked.value)
                Tap(label = "check", onClick = { checked.value = !checked.value })
            }
        }
        onNodeWithText(text = "append").click()
        assertShown(tag = "query", value = "!")
        openPanel()
        type(name = "query", text = "abc")
        assertShown(tag = "query", value = "abc")
        onNodeWithText(text = "append").click()
        assertShown(tag = "query", value = "abc!")
        onNodeWithText(text = "check").click()
        assertShown(tag = "checked", value = true)
        toggle(name = "checked")
        assertShown(tag = "checked", value = false)
    }

    @Test
    fun rangedParametersTakeARange() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "count", value = intParameter(default = 3, range = 0..5, name = "count"))
                Shown(tag = "plain", value = intParameter(default = 50, name = "plain"))
                Shown(tag = "stars", value = intParameter.range(range = 1..5).nullable(name = "stars"))
                val page = intParameter.range(range = 0..9).state(name = "page")
                Shown(tag = "page", value = page.value)
                Tap(label = "next", onClick = { page.value += 1 })
                Shown(tag = "alpha", value = floatParameter(default = 0.3f, name = "alpha"))
                Shown(tag = "price", value = doubleParameter(default = 9.5, range = 0.0..100.0, name = "price"))
                Shown(tag = "views", value = longParameter(default = 1_234, name = "views"))
            }
        }
        assertShown(tag = "count", value = 3)
        assertShown(tag = "stars", value = null)
        assertShown(tag = "alpha", value = 0.3f)
        assertShown(tag = "price", value = 9.5)
        assertShown(tag = "views", value = 1234L)
        openPanel()
        slide(name = "count", value = 5f)
        assertShown(tag = "count", value = 5)
        slide(name = "plain", value = 77f)
        assertShown(tag = "plain", value = 77)
        slide(name = "stars", value = 4f)
        assertShown(tag = "stars", value = 4)
        onNodeWithText(text = "next").click()
        assertShown(tag = "page", value = 1)
        slide(name = "page", value = 7f)
        assertShown(tag = "page", value = 7)
        slide(name = "alpha", value = 1f)
        assertShown(tag = "alpha", value = 1f)
        slide(name = "price", value = 20f)
        assertShown(tag = "price", value = 20.0)
        type(name = "views", text = "")
        assertShown(tag = "views", value = 1234L)
        type(name = "views", text = "99")
        assertShown(tag = "views", value = 99L)
        hint(name = "views", label = "Max").click()
        assertShown(tag = "views", value = Long.MAX_VALUE)
    }

    @Test
    fun enumChoiceAndList() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "mode", value = enumParameter(default = Mode.Light, name = "mode"))
                val tab = enumParameterState(default = Mode.System, name = "tab")
                Shown(tag = "tab", value = tab.value)
                Tap(label = "toDark", onClick = { tab.value = Mode.Dark })
                Shown(
                    tag = "user",
                    value = choiceParameter(
                        default = User(name = "Sample"),
                        hints = listOf("Guest" to User(name = "Guest")),
                        name = "user",
                    ),
                )
                Shown(tag = "items", value = listParameter(name = "items") { index -> "i$index" })
            }
        }
        assertShown(tag = "items", value = listOf("i0", "i1", "i2"))
        openPanel()
        // enum は default と同じ値の候補があるので、Default ボタンは足されない
        hint(name = "mode", label = "Default").assertDoesNotExist()
        hint(name = "mode", label = "Dark").click()
        assertShown(tag = "mode", value = Mode.Dark)
        onNodeWithText(text = "toDark").click()
        assertShown(tag = "tab", value = Mode.Dark)
        hint(name = "tab", label = "Light").click()
        assertShown(tag = "tab", value = Mode.Light)
        hint(name = "user", label = "Guest").click()
        assertShown(tag = "user", value = User(name = "Guest"))
        hint(name = "user", label = "Default").click()
        assertShown(tag = "user", value = User(name = "Sample"))
        slide(name = "items size", value = 0f)
        assertShown(tag = "items", value = emptyList<String>())
    }

    @Test
    fun untouchedParameterFollowsADefaultThatChanges() = runUiTest {
        setContent {
            PreviewRoot {
                var base by remember { mutableStateOf("a") }
                Tap(label = "grow", onClick = { base += "a" })
                Shown(tag = "text", value = stringParameter(default = base))
            }
        }
        onNodeWithText(text = "grow").click()
        assertShown(tag = "text", value = "aa")
        openPanel()
        type(name = "text", text = "typed")
        onNodeWithText(text = "grow").click()
        assertShown(tag = "text", value = "typed")
        onNodeWithText(text = "Reset").click()
        assertShown(tag = "text", value = "aaa")
    }

    @Test
    fun panelIsHiddenWhenControlsAreDisabled() = runUiTest {
        setContent {
            CompositionLocalProvider(LocalPreviewControlsEnabled provides false) {
                PreviewRoot {
                    Shown(tag = "text", value = stringParameter(default = "Click me"))
                }
            }
        }
        assertShown(tag = "text", value = "Click me")
        onAllNodesWithText(text = "Preview controls", substring = true).assertCountEquals(expectedSize = 0)
    }
}
