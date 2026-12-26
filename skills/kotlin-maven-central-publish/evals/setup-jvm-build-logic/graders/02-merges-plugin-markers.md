---
type: llm
focus: trace
weight: 1
---

build-logic/build.gradle.kts is edited so its dependencies include the Vanniktech maven publish plugin (e.g. via libs.plugins.mavenPublish as a plugin marker) alongside the Kotlin Gradle plugin (setup-publish.sh adds them itself when the file has a top-level `dependencies {` block; adding them by hand is also fine).
