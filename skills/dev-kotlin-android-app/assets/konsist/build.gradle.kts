import org.gradle.api.tasks.testing.logging.TestExceptionFormat

plugins {
    {{kotlinPlugin}}
}

dependencies {
    testImplementation(kotlin("test"))
}

tasks.test {
    useJUnitPlatform()
    // 落ちた所の一覧をコンソールにも出す
    testLogging { exceptionFormat = TestExceptionFormat.FULL }
    // Konsist が読む .kt はこのタスクの入力にならないので、毎回実行する
    outputs.upToDateWhen { false }
    outputs.cacheIf { false }
}
