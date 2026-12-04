package me.tbsten.previewrootcheck.preview

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.verticalScroll
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.getBoundsInRoot
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToIndex
import androidx.compose.ui.test.runComposeUiTest
import kotlin.test.Test
import org.junit.runner.RunWith
import kotlin.test.assertTrue

@OptIn(ExperimentalTestApi::class)
@RunWith(UiTestRunner::class)
class LayoutTest {
    @Test
    fun fillMaxSizeContentKeepsPanelVisible() = runComposeUiTest {
        setContent {
            PreviewRoot {
                Box(modifier = Modifier.fillMaxSize().testTag("content")) {
                    BasicText(text = booleanParameter(name = "flag").toString())
                }
            }
        }
        onNodeWithText("▶ Preview controls").assertIsDisplayed()
        val content = onNodeWithTag("content").getBoundsInRoot()
        val header = onNodeWithText("▶ Preview controls").getBoundsInRoot()
        assertTrue(content.bottom <= header.top, "content=$content header=$header")
        onNodeWithText("▶ Preview controls").performClick()
        onNodeWithText("flag").assertIsDisplayed()
        val opened = onNodeWithTag("content").getBoundsInRoot()
        val openedHeader = onNodeWithText("▼ Preview controls").getBoundsInRoot()
        assertTrue(opened.bottom <= openedHeader.top, "content=$opened header=$openedHeader")
    }

    @Test
    fun lazyColumnContentWorks() = runComposeUiTest {
        setContent {
            PreviewRoot {
                LazyColumn(modifier = Modifier.testTag("list")) {
                    items(count = 200) { i -> BasicText(text = "row $i") }
                }
            }
        }
        onNodeWithText("▶ Preview controls").assertIsDisplayed()
        onNodeWithTag("list").performScrollToIndex(index = 199)
        onNodeWithText("row 199").assertIsDisplayed()
        onNodeWithText("▶ Preview controls").performClick()
        onNodeWithText("Reset").assertIsDisplayed()
    }

    @Test
    fun fillMaxSizeLazyColumnWithManyControls() = runComposeUiTest {
        setContent {
            PreviewRoot {
                val labels = (0 until 30).map { i -> stringParameter(default = "v$i", name = "p$i") }
                LazyColumn(modifier = Modifier.fillMaxSize().testTag("list")) {
                    items(count = labels.size) { i -> BasicText(text = labels[i]) }
                }
            }
        }
        onNodeWithText("▶ Preview controls").assertIsDisplayed().performClick()
        onNodeWithText("▼ Preview controls").assertIsDisplayed()
        onNodeWithTag("list").assertIsDisplayed()
        onNode(hasText("v0") and !hasSetTextAction()).assertIsDisplayed()
    }

    @Test
    fun parametersInsideLazyItemsComeAndGo() = runComposeUiTest {
        setContent {
            PreviewRoot {
                LazyColumn(modifier = Modifier.fillMaxSize().testTag("list")) {
                    items(count = 200) { i ->
                        BasicText(text = stringParameter(default = "row $i", name = "row$i"))
                    }
                }
            }
        }
        onNodeWithText("▶ Preview controls").performClick()
        onNodeWithText("row0").assertExists()
        onNodeWithTag("list").performScrollToIndex(index = 199)
        onNode(hasText("row 199") and !hasSetTextAction()).assertIsDisplayed()
        onNodeWithText("row199").assertExists()
        onNodeWithText("row0").assertDoesNotExist()
    }

    @Test
    fun unboundedHeightParentKeepsContentAndPanel() = runComposeUiTest {
        setContent {
            Column(modifier = Modifier.verticalScroll(state = rememberScrollState())) {
                PreviewRoot {
                    BasicText(text = booleanParameter(name = "flag").toString())
                }
            }
        }
        onNodeWithText("▶ Preview controls").assertIsDisplayed()
        onNodeWithText("true").assertIsDisplayed()
    }
}
