package me.tbsten.previewrootcheck.preview

import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.runComposeUiTest
import kotlin.math.roundToInt
import kotlin.test.Test
import org.junit.runner.RunWith

// The snippets of references/preview-root/add-parameter.md and references/rules/preview-root.md, compiled and run.

data class DocUser(val name: String) {
    companion object {
        val Sample = DocUser(name = "Sample")
        val Guest = DocUser(name = "Guest")
    }
}

data class Rating(val stars: Int) {
    companion object {
        val Zero = Rating(stars = 0)
    }
}

@Composable
fun RatingBar(
    rating: Rating,
    onRatingChange: (Rating) -> Unit,
) {
    Tap(label = "rate ${rating.stars}", onClick = { onRatingChange(Rating(stars = rating.stars + 1)) })
}

data class Percent(val value: Int) : Comparable<Percent> {
    override fun compareTo(other: Percent): Int = value.compareTo(other.value)
}

enum class UiState { Loaded, Loading, Error }

data class FeatureFlags(val newHome: Boolean)

val LocalFeatureFlags = staticCompositionLocalOf { FeatureFlags(newHome = false) }

val PreviewRootScope.userParameter: PreviewParameterFactory<DocUser>
    get() = parameterFactory(
        name = "user",
        default = DocUser.Sample,
        hints = listOf(
            "Guest" to DocUser.Guest,
            "Long name" to DocUser.Sample.copy(name = "a".repeat(n = 100)),
        ),
    )

val PreviewRootScope.ratingParameter: PreviewParameterFactory<Rating>
    get() = parameterFactory(
        name = "rating",
        default = Rating.Zero,
    ) { value, onValueChange ->
        RatingBar(
            rating = value,
            onRatingChange = onValueChange,
        )
    }

val PreviewRootScope.percentParameter: PreviewRangedParameterFactory<Percent>
    get() = rangedParameterFactory(
        name = "percent",
        default = Percent(value = 0),
        range = Percent(value = 0)..Percent(value = 100),
        number = PreviewNumber(
            toDouble = { it.value.toDouble() },
            fromDouble = { Percent(value = it.roundToInt()) },
            step = 1.0,
            label = { "${it.value}%" },
        ),
    )

internal object FeatureFlagEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val newHome = choiceParameter(
            default = LocalFeatureFlags.current.newHome,
            hints = listOf(
                "On" to true,
                "Off" to false,
            ),
            name = "newHome",
        )
        CompositionLocalProvider(
            LocalFeatureFlags provides FeatureFlags(newHome = newHome),
            content = content,
        )
    }
}

@Composable
fun MyButton(
    text: String,
    enabled: Boolean,
    badge: String?,
    onClick: () -> Unit,
) {
    Tap(label = "$text $enabled $badge", onClick = onClick)
}

@Composable
private fun MyButtonPreview() = PreviewRoot {
    MyButton(
        text = stringParameter(
            default = "Click me",
            hints = listOf("Emoji" to "🎉🎉🎉"),
        ),
        enabled = booleanParameter(name = "enabled"),
        badge = stringParameter.nullable(name = "badge"),
        onClick = event(name = "onClick"),
    )
}

@OptIn(ExperimentalTestApi::class)
@RunWith(UiTestRunner::class)
class DocSamplesTest {
    @Test
    fun previewOfTheRule() = runComposeUiTest {
        setContent { MyButtonPreview() }
        onNodeWithText(text = "Click me true null").click()
        onNodeWithText(text = "▶ Preview controls · onClick ×1").assertExists()
    }

    @Test
    fun kindsOfTheGuide() = runComposeUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "user", value = userParameter(default = DocUser.Sample))
                Shown(tag = "rating", value = ratingParameter())
                Shown(tag = "percent", value = percentParameter.stepper(name = "percent"))
                Shown(
                    tag = "state",
                    value = choiceParameter(
                        default = UiState.Loaded,
                        hints = listOf(
                            "Loading" to UiState.Loading,
                            "Error" to UiState.Error,
                        ),
                        name = "state",
                    ),
                )
                with(FeatureFlagEnvironment) {
                    Provide {
                        Shown(tag = "flag", value = LocalFeatureFlags.current.newHome)
                    }
                }
            }
        }
        openPanel()
        hint(name = "user", label = "Guest").click()
        assertShown(tag = "user", value = DocUser.Guest)
        onNodeWithText(text = "rate 0").click()
        assertShown(tag = "rating", value = Rating(stars = 1))
        hint(name = "percent", label = "+").click()
        assertShown(tag = "percent", value = Percent(value = 1))
        onNodeWithText(text = "1%").assertExists()
        hint(name = "state", label = "Error").click()
        assertShown(tag = "state", value = UiState.Error)
        hint(name = "newHome", label = "On").click()
        assertShown(tag = "flag", value = true)
    }
}
