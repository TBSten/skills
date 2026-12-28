// :domain:model:testing の KSP processor。プロジェクトの version catalog・convention plugin があればそれに合わせて書き換える
plugins {
    kotlin("jvm")
}

dependencies {
    implementation("com.google.devtools.ksp:symbol-processing-api:2.3.16")
    implementation("com.squareup:kotlinpoet-ksp:2.5.0")
}

kotlin {
    compilerOptions {
        allWarningsAsErrors = true
    }
}
