dependencies {
    "implementation"(project(":common"))
    "implementation"(project(":domain"))
    "implementation"(project(":data"))
    "implementation"("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.11.0")
    "testImplementation"(project(":testing"))
    "testImplementation"("io.ktor:ktor-client-core:3.6.3")
    "testImplementation"(kotlin("test"))
    "testImplementation"("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.11.0")
}
