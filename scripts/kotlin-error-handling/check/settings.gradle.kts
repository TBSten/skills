pluginManagement {
    repositories {
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode = RepositoriesMode.FAIL_ON_PROJECT_REPOS
    repositories {
        mavenCentral()
        google()
    }
}

rootProject.name = "kotlin-error-handling-check"

include(":common")
include(":domain")
include(":data")
include(":ui")
include(":testing")
include(":feature")
