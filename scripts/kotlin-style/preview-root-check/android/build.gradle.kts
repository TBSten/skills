import org.jetbrains.kotlin.gradle.tasks.KotlinCompile

plugins {
    alias(libs.plugins.android.library)
    alias(libs.plugins.kotlin.compose)
}

// -Pmaterial=2 で Material 2 のパネルを確かめる。既定は Material 3
val material = providers.gradleProperty("material").getOrElse("3")
val checkPackage = "me.tbsten.previewrootcheck"
val skillDir = rootDir.resolve("../../../skills/kotlin-style")
val kitDir = layout.buildDirectory.dir("generated/previewRoot/kotlin")

// kit は手でコピーせず、利用者と同じ install script で置く。Android 用のファイル (DarkThemeEnvironment) が入る
val installPreviewRoot = tasks.register<Exec>("installPreviewRoot") {
    inputs.dir(skillDir.resolve("assets/preview-root"))
    inputs.file(skillDir.resolve("scripts/preview_root.py"))
    inputs.property("material", material)
    outputs.dir(kitDir)
    val dest = kitDir.map { it.dir("${checkPackage.replace('.', '/')}/preview").asFile }
    doFirst {
        // Material の版を切り替えたとき、前の版のファイルが残らないようにする
        dest.get().deleteRecursively()
    }
    commandLine(
        "python3",
        skillDir.resolve("scripts/preview_root.py").path,
        "install",
        "--dest", dest.get().path,
        "--tier", "3",
        "--package", "$checkPackage.preview",
        "--theme", "$checkPackage.theme.AppTheme",
        "--material", material,
        "--platform", "android",
    )
}

android {
    namespace = checkPackage
    compileSdk {
        version = release(37)
    }
    defaultConfig {
        minSdk = 24
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    buildFeatures {
        compose = true
    }
    testOptions {
        unitTests {
            // Robolectric が ui-test-manifest の Activity を見つけるのに要る
            isIncludeAndroidResources = true
        }
    }
    sourceSets {
        getByName("main") {
            // AGP の source set は Provider を受け取らないので path を渡し、task への依存は下の preBuild で張る
            kotlin.directories += kitDir.get().asFile.path
            kotlin.directories += rootDir.resolve("src/material$material/kotlin").path
        }
        getByName("test") {
            kotlin.directories += rootDir.resolve("src/test/kotlin").path
            kotlin.directories += rootDir.resolve("src/testMaterial$material/kotlin").path
            kotlin.directories += rootDir.resolve("src/testAndroid/kotlin").path
            resources.directories += rootDir.resolve("src/testAndroid/resources").path
        }
    }
}

tasks.named("preBuild") {
    dependsOn(installPreviewRoot)
}

tasks.withType<KotlinCompile>().configureEach {
    compilerOptions {
        allWarningsAsErrors.set(true)
    }
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.foundation)
    implementation(if (material == "2") libs.androidx.compose.material else libs.androidx.compose.material3)
    implementation(libs.androidx.compose.ui.tooling.preview)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
    testImplementation(libs.kotlin.test.junit)
    testImplementation(libs.androidx.compose.ui.test.junit4)
    testImplementation(libs.robolectric)
}

tasks.withType<Test>().configureEach {
    testLogging {
        events("failed")
        showStandardStreams = true
    }
}
