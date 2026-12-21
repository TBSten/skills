plugins {
    kotlin("jvm") version "2.5.0" apply false
    id("com.google.devtools.ksp") version "2.3.16" apply false
}

subprojects {
    plugins.withId("org.jetbrains.kotlin.jvm") {
        extensions.configure<org.jetbrains.kotlin.gradle.dsl.KotlinJvmProjectExtension> {
            jvmToolchain(21)
            compilerOptions {
                allWarningsAsErrors = true
            }
        }
    }
}
