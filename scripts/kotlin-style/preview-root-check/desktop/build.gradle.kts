plugins {
    alias(libs.plugins.kotlin.jvm)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.compose.multiplatform)
}

// -Pmaterial=2 で Material 2 のパネルを確かめる。既定は Material 3
val material = providers.gradleProperty("material").getOrElse("3")
val checkPackage = "me.tbsten.previewrootcheck"
val skillDir = rootDir.resolve("../../../skills/kotlin-style")
val kitDir = layout.buildDirectory.dir("generated/previewRoot/kotlin")

// kit は手でコピーせず、利用者と同じ install script で置く。script の package・テーマの差し込みも一緒に確かめられる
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
        "--platform", "other",
    )
}

kotlin {
    compilerOptions {
        // ルール all-warnings-as-errors に載せている書き方そのまま
        allWarningsAsErrors = true
    }
    sourceSets {
        main {
            kotlin.srcDir(installPreviewRoot)
            kotlin.srcDir(rootDir.resolve("src/material$material/kotlin"))
        }
        test {
            kotlin.srcDir(rootDir.resolve("src/test/kotlin"))
            kotlin.srcDir(rootDir.resolve("src/testMaterial$material/kotlin"))
            kotlin.srcDir(rootDir.resolve("src/testDesktop/kotlin"))
        }
    }
}

dependencies {
    implementation(compose.desktop.currentOs)
    implementation(if (material == "2") libs.compose.material else libs.compose.material3)
    implementation(libs.compose.ui.tooling.preview)
    testImplementation(libs.kotlin.test.junit)
    testImplementation(libs.compose.ui.test.junit4)
}

tasks.test {
    systemProperty("java.awt.headless", "true")
    testLogging {
        events("failed")
        showStandardStreams = true
    }
}
