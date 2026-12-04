package me.tbsten.previewrootcheck.preview

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.ui.Modifier
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.LocalInspectionMode
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import org.junit.runner.RunWith

@OptIn(ExperimentalTestApi::class)
@RunWith(UiTestRunner::class)
class EnvironmentTest {
    @Test
    fun environmentsAreFoldedApartFromTheParameters() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "text", value = stringParameter(default = "Click me"))
            }
        }
        openPanel()
        onNodeWithText(text = "text").assertExists()
        onAllNodesWithText(text = "fontScale").assertCountEquals(expectedSize = 0)
        openEnvironment()
        onNodeWithText(text = "fontScale").assertExists()
        onNodeWithText(text = "layoutDirection").assertExists()
    }

    @Test
    fun aPreviewWithoutParametersStillGetsTheEnvironments() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "fontScale", value = LocalDensity.current.fontScale)
            }
        }
        openPanel()
        openEnvironment()
        slide(name = "fontScale", value = 2f)
        assertShown(tag = "fontScale", value = 2f)
    }

    @Test
    fun densityFontScaleLayoutDirectionAndInspectionMode() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "density", value = LocalDensity.current.density)
                Shown(tag = "fontScale", value = LocalDensity.current.fontScale)
                Shown(tag = "direction", value = LocalLayoutDirection.current)
                Shown(tag = "inspection", value = LocalInspectionMode.current)
            }
        }
        assertShown(tag = "direction", value = LayoutDirection.Ltr)
        assertShown(tag = "inspection", value = false)
        openPanel()
        openEnvironment()
        slide(name = "density", value = 3f)
        assertShown(tag = "density", value = 3f)
        slide(name = "fontScale", value = 1.5f)
        assertShown(tag = "fontScale", value = 1.5f)
        hint(name = "layoutDirection", label = "Rtl").click()
        assertShown(tag = "direction", value = LayoutDirection.Rtl)
        toggle(name = "inspectionMode")
        assertShown(tag = "inspection", value = true)
        onNodeWithText(text = "Reset").click()
        assertShown(tag = "density", value = 1f)
        assertShown(tag = "direction", value = LayoutDirection.Ltr)
    }

    @Test
    fun thePanelDoesNotFollowTheDensityOfTheContent() = runUiTest {
        setContent {
            PreviewRoot {
                // A size in dp, so the check does not depend on how the platform measures text
                Box(modifier = Modifier.size(size = 10.dp).testTag(tag = "box"))
            }
        }
        openPanel()
        openEnvironment()
        val panelBefore = onNodeWithText(text = "Reset").fetchSemanticsNode().size
        val contentBefore = shown(tag = "box").fetchSemanticsNode().size
        slide(name = "density", value = 3f)
        waitForIdle()
        val panelAfter = onNodeWithText(text = "Reset").fetchSemanticsNode().size
        val contentAfter = shown(tag = "box").fetchSemanticsNode().size
        assertEquals(expected = panelBefore, actual = panelAfter)
        assertEquals(expected = contentBefore.width * 3, actual = contentAfter.width, message = "before=$contentBefore after=$contentAfter")
    }

    @Test
    fun openedLinksAndHapticsBecomeEvents() = runUiTest {
        setContent {
            PreviewRoot {
                val uriHandler = LocalUriHandler.current
                val hapticFeedback = LocalHapticFeedback.current
                Tap(label = "link", onClick = { uriHandler.openUri(uri = "https://example.com") })
                Tap(label = "buzz", onClick = { hapticFeedback.performHapticFeedback(hapticFeedbackType = HapticFeedbackType.LongPress) })
            }
        }
        onNodeWithText(text = "link").click()
        onNodeWithText(text = "▶ Preview controls · openUri(https://example.com) ×1").assertExists()
        onNodeWithText(text = "buzz").click()
        onNodeWithText(text = "▶ Preview controls · performHapticFeedback(LongPress) ×1").assertExists()
    }

    @Test
    fun changingAnEnvironmentKeepsTheParameters() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "text", value = stringParameter(default = "Click me"))
            }
        }
        openPanel()
        type(name = "text", text = "typed")
        openEnvironment()
        hint(name = "layoutDirection", label = "Rtl").click()
        hint(name = "background", label = "primary").click()
        hint(name = "contentColor", label = "error").click()
        onNodeWithText(text = "textStyle").assertExists()
        assertShown(tag = "text", value = "typed")
        onAllNodesWithText(text = "text").assertCountEquals(expectedSize = 1)
    }
}
