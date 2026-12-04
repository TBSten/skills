package me.tbsten.previewrootcheck.preview

import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.runComposeUiTest
import kotlin.test.Test
import org.junit.runner.RunWith

@OptIn(ExperimentalTestApi::class)
@RunWith(UiTestRunner::class)
class StylesTest {
    @Test
    fun numbersCanBeSteppedTypedOrDragged() = runComposeUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "page", value = intParameter.stepper(default = 3, range = 0..5, name = "page"))
                Shown(tag = "n", value = intParameter.field(default = 3, name = "n"))
                Shown(tag = "price", value = doubleParameter.field(default = 9.99, range = 0.0..100.0, name = "price"))
                Shown(tag = "level", value = longParameter.range(range = 0L..100L).slider(default = 5, name = "level"))
                Shown(tag = "alpha", value = floatParameter.stepper(default = 0.5f, name = "alpha"))
                Shown(tag = "maybe", value = intParameter.stepper.nullable(name = "maybe"))
            }
        }
        openPanel()
        hint(name = "page", label = "+").click()
        assertShown(tag = "page", value = 4)
        hint(name = "page", label = "+").click()
        hint(name = "page", label = "+").click()
        assertShown(tag = "page", value = 5)
        hint(name = "page", label = "-").click()
        assertShown(tag = "page", value = 4)
        onNode(matcher = hasText(text = "4") and inControl(name = "page")).assertExists()
        type(name = "n", text = "42")
        assertShown(tag = "n", value = 42)
        type(name = "n", text = "1000")
        assertShown(tag = "n", value = 100)
        type(name = "price", text = "12.5")
        assertShown(tag = "price", value = 12.5)
        type(name = "price", text = "-")
        assertShown(tag = "price", value = 12.5)
        slide(name = "level", value = 80f)
        assertShown(tag = "level", value = 80L)
        hint(name = "alpha", label = "+").click()
        assertShown(tag = "alpha", value = 0.6f)
        hint(name = "maybe", label = "+").click()
        assertShown(tag = "maybe", value = 1)
    }

    @Test
    fun choicesFoldIntoADropdownWhenTheyAreMany() = runComposeUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "few", value = enumParameter(default = Mode.Light, name = "few"))
                Shown(
                    tag = "many",
                    value = choiceParameter(
                        default = 0,
                        hints = (0..9).map { "n$it" to it },
                        name = "many",
                    ),
                )
            }
        }
        openPanel()
        val folded = hasText(text = "▾", substring = true) and SemanticsMatcher.keyIsDefined(key = SemanticsActions.OnClick)
        onAllNodes(matcher = folded and inControl(name = "few")).assertCountEquals(expectedSize = 0)
        onNodeWithText(text = "✓ Light").assertExists()
        onNodeWithText(text = "n0 ▾").assertExists()
        onNodeWithText(text = "n7").assertDoesNotExist()
        onNodeWithText(text = "n0 ▾").click()
        onNodeWithText(text = "◉ n0").assertExists()
        onNodeWithText(text = "○ n7").click()
        assertShown(tag = "many", value = 7)
        onNodeWithText(text = "n7 ▾").assertExists()
        onNodeWithText(text = "○ n0").assertDoesNotExist()
    }

    @Test
    fun choiceStyleCanBeChosen() = runComposeUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "d", value = stringParameter.dropdown(default = "a", name = "d"))
                Shown(tag = "r", value = enumParameter(default = Mode.Light, name = "r", style = PreviewChoiceStyle.Radio))
                Shown(
                    tag = "w",
                    value = choiceParameter(
                        default = 0,
                        hints = (0..9).map { "n$it" to it },
                        name = "w",
                        style = PreviewChoiceStyle.Row,
                    ),
                )
                Shown(tag = "s", value = shapeParameter.radio(name = "s").toString().take(n = 3))
                Shown(tag = "nd", value = stringParameter.dropdown.nullable(name = "nd"))
            }
        }
        openPanel()
        onNode(matcher = hasText(text = "Default ▾") and inControl(name = "d")).assertExists()
        hint(name = "d", label = "Empty").click()
        assertShown(tag = "d", value = "")
        onNodeWithText(text = "◉ Light").assertExists()
        onNodeWithText(text = "○ Dark").click()
        assertShown(tag = "r", value = Mode.Dark)
        onNodeWithText(text = "n9").click()
        assertShown(tag = "w", value = 9)
        onNodeWithText(text = "○ Circle").assertExists()
        hint(name = "nd", label = "Long").click()
        assertShown(tag = "nd", value = "The quick brown fox jumps over the lazy dog. ".repeat(8).trim())
    }

    @Test
    fun editorOfOneCallCanBeReplaced() = runComposeUiTest {
        setContent {
            PreviewRoot {
                val custom = stringParameter.editor { value, onValueChange ->
                    Tap(label = "shout $value", onClick = { onValueChange(value.uppercase()) })
                }
                Shown(tag = "custom", value = custom(default = "abc", name = "custom"))
            }
        }
        openPanel()
        onNodeWithText(text = "shout abc").click()
        assertShown(tag = "custom", value = "ABC")
        hint(name = "custom", label = "Empty").click()
        assertShown(tag = "custom", value = "")
    }
}
