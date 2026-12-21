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
    }
}

rootProject.name = "kotlin-domain-model-check"

include(":domain:model")
include(":domain:model:testing")
include(":domain:model:testing:processor")
include(":feature:item")
include(":feature:home")
