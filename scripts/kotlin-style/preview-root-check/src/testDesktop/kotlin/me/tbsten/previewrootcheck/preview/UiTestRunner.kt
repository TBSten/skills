package me.tbsten.previewrootcheck.preview

import org.junit.runners.BlockJUnit4ClassRunner

/** The shared tests name one runner. On desktop it is the plain JUnit 4 one. */
class UiTestRunner(testClass: Class<*>) : BlockJUnit4ClassRunner(testClass)
