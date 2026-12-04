package me.tbsten.previewrootcheck.preview

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.ui.test.ExperimentalTestApi
import kotlin.test.Test
import org.junit.runner.RunWith

@OptIn(ExperimentalTestApi::class)
@RunWith(UiTestRunner::class)
class DarkThemeEnvironmentTest {
    @Test
    fun darkThemeSwitchesWhatTheThemeReads() = runUiTest {
        setContent {
            PreviewRoot {
                Shown(tag = "dark", value = isSystemInDarkTheme())
            }
        }
        assertShown(tag = "dark", value = false)
        openPanel()
        openEnvironment()
        toggle(name = "darkTheme")
        assertShown(tag = "dark", value = true)
        toggle(name = "darkTheme")
        assertShown(tag = "dark", value = false)
    }
}
