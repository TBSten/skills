// dev_app.py install kotlinx-datetime が書いた version catalog と commonMain の依存で、実際にビルドとテストが通るかを見る。
// check/run.sh --online が作業用ディレクトリに写してから install をかける (この写しには kotlinx-datetime が入っていない)
pluginManagement {
    repositories {
        gradlePluginPortal()
        mavenCentral()
    }
}

dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "library-build"
include(":shared")
