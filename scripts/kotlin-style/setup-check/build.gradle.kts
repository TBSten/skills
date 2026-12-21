import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    kotlin("jvm") version "2.5.0"
}

// references/setup/android-config-object.md: 数値で書けない版は object から作る
java {
    targetCompatibility = JavaVersion.toVersion(AndroidConfig.JvmVersion)
}

kotlin {
    jvmToolchain(AndroidConfig.JvmVersion)
    compilerOptions {
        jvmTarget = JvmTarget.fromTarget(AndroidConfig.JvmVersion.toString())
        // references/setup/all-warnings-as-errors.md
        allWarningsAsErrors = true
    }
}

dependencies {
    // references/rules/invoke-on-completion-callbacks.md の拡張
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.10.2")
    // references/setup/kotest.md
    testImplementation("io.kotest:kotest-runner-junit5:6.2.7")
    testImplementation("io.kotest:kotest-assertions-core:6.2.7")
    // JUnit 4 のテストが残る module を再現する
    testImplementation("junit:junit:4.13.2")
    testRuntimeOnly("org.junit.vintage:junit-vintage-engine:5.13.4")
}

tasks.withType<Test>().configureEach {
    useJUnitPlatform()
}
