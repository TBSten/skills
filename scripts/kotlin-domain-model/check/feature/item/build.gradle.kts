plugins {
    kotlin("jvm")
}

dependencies {
    implementation(project(":domain:model"))
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.11.0")
    testImplementation(project(":domain:model:testing"))
    testImplementation("io.kotest:kotest-runner-junit5:6.3.0")
    testImplementation("io.kotest:kotest-assertions-core:6.3.0")
}

tasks.test {
    useJUnitPlatform()
}
