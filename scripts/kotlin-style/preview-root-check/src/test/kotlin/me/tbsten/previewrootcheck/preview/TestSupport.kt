package me.tbsten.previewrootcheck.preview

import androidx.compose.foundation.clickable
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.SemanticsNodeInteraction
import androidx.compose.ui.test.SemanticsNodeInteractionsProvider
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.isToggleable
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performSemanticsAction
import androidx.compose.ui.test.performTextReplacement
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.ComposeUiTest
import androidx.compose.ui.test.runComposeUiTest
import kotlin.test.assertTrue

/**
 * The one entry point of the tests.
 * The newer Compose versions deprecate this `runComposeUiTest` for the one in the `v2` package.
 * The tests stay on this one, so the same sources also run on a Compose version that has no `v2`.
 */
@OptIn(ExperimentalTestApi::class)
@Suppress("DEPRECATION")
fun runUiTest(block: ComposeUiTest.() -> Unit) = runComposeUiTest { block() }

/** A text the tests read back: the value a parameter gave to the previewed composable. */
@Composable
fun Shown(
    tag: String,
    value: Any?,
) {
    BasicText(
        text = value.toString(),
        modifier = Modifier.testTag(tag = tag),
    )
}

@Composable
fun Tap(
    label: String,
    onClick: () -> Unit,
) {
    BasicText(
        text = label,
        modifier = Modifier.clickable(onClick = onClick),
    )
}

/** Callbacks that take one value, like `onItemClick`. */
@Composable
fun Picker(onPick: (String) -> Unit) {
    Tap(label = "pick", onClick = { onPick("apple") })
}

/** Callbacks that take two and three values, like `onMove(from, to)`. */
@Composable
fun Mover(
    onMove: (Int, Int) -> Unit,
    onResize: (Int, Int, Boolean) -> Unit,
) {
    Tap(label = "move", onClick = { onMove(1, 2) })
    Tap(label = "resize", onClick = { onResize(3, 4, true) })
}

/** Clicks through semantics, so a node scrolled out of the panel can be clicked too. */
fun SemanticsNodeInteraction.click(): SemanticsNodeInteraction = performSemanticsAction(key = SemanticsActions.OnClick)

fun SemanticsNodeInteractionsProvider.shown(tag: String): SemanticsNodeInteraction = onNodeWithTag(testTag = tag)

fun SemanticsNodeInteractionsProvider.assertShown(
    tag: String,
    value: Any?,
) {
    onNodeWithTag(testTag = tag).assertTextEquals(value.toString())
}

fun SemanticsNodeInteractionsProvider.openPanel() {
    onNodeWithText(text = "▶ Preview controls", substring = true).click()
}

fun SemanticsNodeInteractionsProvider.openEnvironment() {
    onNodeWithText(text = "▶ Environment").click()
}

fun inControl(name: String): SemanticsMatcher = hasAnyAncestor(hasTestTag(testTag = "PreviewControl:$name"))

/**
 * The hint (or choice) button of the control [name]; its label may carry a mark (✓, ◉, ○).
 * A folded dropdown is unfolded first, so the button can be looked up.
 */
fun SemanticsNodeInteractionsProvider.hint(
    name: String,
    label: String,
): SemanticsNodeInteraction {
    val clickable = SemanticsMatcher.keyIsDefined(key = SemanticsActions.OnClick)
    val folded = onAllNodes(matcher = hasText(text = "▾", substring = true) and inControl(name = name) and clickable)
    if (folded.fetchSemanticsNodes().isNotEmpty()) {
        folded[0].click()
    }
    val labels = listOf(label, "✓ $label", "◉ $label", "○ $label").map { hasText(text = it) }.reduce { a, b -> a or b }
    return onNode(matcher = labels and inControl(name = name) and clickable)
}

fun SemanticsNodeInteractionsProvider.type(
    name: String,
    text: String,
) {
    onNode(matcher = hasSetTextAction() and inControl(name = name)).performTextReplacement(text = text)
}

fun SemanticsNodeInteractionsProvider.toggle(name: String) {
    onNode(matcher = isToggleable() and inControl(name = name)).click()
}

@OptIn(ExperimentalTestApi::class)
fun SemanticsNodeInteractionsProvider.slide(
    name: String,
    value: Float,
    index: Int = 0,
) {
    onAllNodes(matcher = SemanticsMatcher.keyIsDefined(key = SemanticsActions.SetProgress) and inControl(name = name))[index]
        .performSemanticsAction(key = SemanticsActions.SetProgress) { setProgress ->
            assertTrue(actual = setProgress(value), message = "the slider of $name did not take $value")
        }
}
