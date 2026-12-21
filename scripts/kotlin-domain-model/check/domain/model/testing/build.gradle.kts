plugins {
    kotlin("jvm")
    id("com.google.devtools.ksp")
}

dependencies {
    api(project(":domain:model"))
    api("io.kotest:kotest-property:6.3.0")
    ksp(project(":domain:model:testing:processor"))
}

ksp {
    arg("kotlinDomainModel.generateArb", "com.example.domain.model.testing.GenerateArb")
}
