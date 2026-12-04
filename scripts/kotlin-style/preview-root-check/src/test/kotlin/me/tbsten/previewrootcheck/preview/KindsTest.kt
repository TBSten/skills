package me.tbsten.previewrootcheck.preview

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.RectangleShape
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.runComposeUiTest
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.height
import androidx.compose.ui.unit.width
import androidx.compose.ui.unit.sp
import kotlin.test.Test
import org.junit.runner.RunWith
import kotlin.test.assertEquals
import kotlin.time.Duration
import kotlin.time.Duration.Companion.seconds

@OptIn(ExperimentalTestApi::class)
@RunWith(UiTestRunner::class)
class KindsTest {
    @Test
    fun dpSpAndColor() = runComposeUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "size", value = dpParameter(default = 24.dp, range = 16.dp..96.dp, name = "size"))
                Shown(tag = "gap", value = dpParameter(default = Dp.Unspecified, name = "gap"))
                Shown(tag = "fontSize", value = spParameter(default = TextUnit.Unspecified, name = "fontSize"))
                Shown(tag = "tint", value = colorParameter(default = Color.Blue, name = "tint"))
                Shown(tag = "border", value = colorParameter.nullable(name = "border"))
            }
        }
        assertShown(tag = "size", value = 24.dp)
        assertShown(tag = "gap", value = Dp.Unspecified)
        assertShown(tag = "fontSize", value = TextUnit.Unspecified)
        assertShown(tag = "tint", value = Color.Blue)
        assertShown(tag = "border", value = null)
        openPanel()
        onAllNodes(matcher = hasText(text = "Unspecified") and inControl(name = "gap")).assertCountEquals(expectedSize = 1)
        onAllNodes(matcher = hasText(text = "Unspecified") and inControl(name = "fontSize")).assertCountEquals(expectedSize = 1)
        slide(name = "size", value = 96f)
        assertShown(tag = "size", value = 96.dp)
        slide(name = "gap", value = 8f)
        assertShown(tag = "gap", value = 8.dp)
        slide(name = "fontSize", value = 20f)
        assertShown(tag = "fontSize", value = 20.sp)
        hint(name = "tint", label = "Red").click()
        assertShown(tag = "tint", value = Color.Red)
        hint(name = "tint", label = "primary").assertExists()
        hint(name = "border", label = "Black").click()
        assertShown(tag = "border", value = Color.Black)
    }

    @Test
    fun slots() = runComposeUiTest {
        setContent {
            PreviewRoot {
                val icon = slotParameter(default = { BasicText(text = "MyIcon") }, name = "icon")
                Box(modifier = Modifier.testTag(tag = "icon")) { icon() }
                val trailing = slotParameter.nullable(name = "trailing")
                Shown(tag = "hasTrailing", value = trailing != null)
                Row { trailing?.invoke() }
            }
        }
        onNodeWithText(text = "MyIcon").assertExists()
        assertShown(tag = "hasTrailing", value = false)
        openPanel()
        hint(name = "icon", label = "Text").click()
        onNodeWithText(text = "MyIcon").assertDoesNotExist()
        onNodeWithText(text = "Slot").assertExists()
        hint(name = "icon", label = "Large box").click()
        assertEquals(expected = 240.dp, actual = onNodeWithTag(testTag = "icon").getUnclippedBoundsInRoot().height)
        hint(name = "icon", label = "Default").click()
        onNodeWithText(text = "MyIcon").assertExists()
        hint(name = "trailing", label = "Text").click()
        assertShown(tag = "hasTrailing", value = true)
        onNodeWithText(text = "Slot").assertExists()
    }

    @Test
    fun presetKindsOfTier2() = runComposeUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "shape", value = shapeParameter(default = RectangleShape) == CircleShape)
                Shown(tag = "style", value = textStyleParameter(default = TextStyle.Default, name = "style").fontSize)
                Shown(tag = "padding", value = paddingParameter(default = PaddingValues(all = 4.dp)).calculateTopPadding())
                Box(modifier = modifierParameter().testTag(tag = "box")) {
                    BasicText(text = "x", modifier = Modifier.padding(all = 0.dp))
                }
            }
        }
        assertShown(tag = "shape", value = false)
        assertShown(tag = "padding", value = 4.dp)
        openPanel()
        // Rectangle は default と同じなので Default ボタンは足されない
        hint(name = "shape", label = "Default").assertDoesNotExist()
        hint(name = "shape", label = "Circle").click()
        assertShown(tag = "shape", value = true)
        hint(name = "style", label = ThemeStyleLabel).click()
        assertShown(tag = "style", value = ThemeStyleSize)
        hint(name = "padding", label = "16").click()
        assertShown(tag = "padding", value = 16.dp)
        hint(name = "padding", label = "Default").click()
        assertShown(tag = "padding", value = 4.dp)
        hint(name = "modifier", label = "size 240").click()
        assertEquals(expected = 240.dp, actual = onNodeWithTag(testTag = "box").getUnclippedBoundsInRoot().width)
    }

    @Test
    fun kindsOfTier3() = runComposeUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "alignment", value = alignmentParameter(default = Alignment.Center) == Alignment.BottomEnd)
                Shown(tag = "h", value = horizontalAlignmentParameter() == Alignment.End)
                Shown(tag = "v", value = verticalAlignmentParameter() == Alignment.Bottom)
                Shown(tag = "ha", value = horizontalArrangementParameter() == Arrangement.SpaceBetween)
                Shown(tag = "va", value = verticalArrangementParameter() == Arrangement.Bottom)
                Shown(tag = "textAlign", value = textAlignParameter())
                Shown(tag = "weight", value = fontWeightParameter().weight)
                Shown(tag = "scale", value = contentScaleParameter() == ContentScale.Crop)
                val painter = painterParameter()
                Shown(tag = "painter", value = painter.intrinsicSize.width)
                Image(painter = painter, contentDescription = null)
                Shown(tag = "elapsed", value = durationParameter(default = 2.seconds, name = "elapsed"))
                Shown(tag = "timeout", value = durationParameter(default = 90.seconds, range = Duration.ZERO..120.seconds, name = "timeout"))
                Shown(tag = "box", value = dpSizeParameter(default = DpSize(width = 120.dp, height = 80.dp), name = "box"))
            }
        }
        assertShown(tag = "textAlign", value = TextAlign.Start)
        assertShown(tag = "weight", value = 400)
        assertShown(tag = "painter", value = 200f)
        assertShown(tag = "elapsed", value = 2.seconds)
        openPanel()
        hint(name = "alignment", label = "BottomEnd").click()
        assertShown(tag = "alignment", value = true)
        hint(name = "horizontalAlignment", label = "End").click()
        assertShown(tag = "h", value = true)
        hint(name = "verticalAlignment", label = "Bottom").click()
        assertShown(tag = "v", value = true)
        hint(name = "horizontalArrangement", label = "SpaceBetween").click()
        assertShown(tag = "ha", value = true)
        hint(name = "verticalArrangement", label = "Bottom").click()
        assertShown(tag = "va", value = true)
        hint(name = "textAlign", label = "Center").click()
        assertShown(tag = "textAlign", value = TextAlign.Center)
        hint(name = "fontWeight", label = "Bold").click()
        assertShown(tag = "weight", value = FontWeight.Bold.weight)
        hint(name = "contentScale", label = "Crop").click()
        assertShown(tag = "scale", value = true)
        hint(name = "painter", label = "Wide 16:9").click()
        assertShown(tag = "painter", value = 320f)
        slide(name = "elapsed", value = 5000f)
        assertShown(tag = "elapsed", value = 5.seconds)
        slide(name = "timeout", value = 120_000f)
        assertShown(tag = "timeout", value = 120.seconds)
        slide(name = "box", value = 200f, index = 1)
        assertShown(tag = "box", value = DpSize(width = 120.dp, height = 200.dp))
    }
}
