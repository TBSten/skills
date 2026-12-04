package me.tbsten.previewrootcheck.preview

import org.robolectric.RobolectricTestRunner

/** The shared tests name one runner. On Android it is Robolectric's, so they run on the JVM without a device. */
class UiTestRunner(testClass: Class<*>) : RobolectricTestRunner(testClass)
