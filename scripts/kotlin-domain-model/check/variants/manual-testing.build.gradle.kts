// KSP を使わない形 (setup.py に --ksp を渡さない) の :domain:model:testing。run.sh が差し替えて、scaffold_samples.py の arbitrary { } の形がコンパイルできるかを見る
plugins {
    kotlin("jvm")
}

dependencies {
    api(project(":domain:model"))
    api("io.kotest:kotest-property:6.3.0")
}
