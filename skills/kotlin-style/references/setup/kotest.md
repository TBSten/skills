# `kotest` を入れる

JVM と Android の unit test に kotest (FreeSpec) を入れる。Kotlin Multiplatform の `commonTest` に入れるときは、kotest の Gradle plugin が要るので、kotest の公式ドキュメントの手順に従う。

## Step 1: 依存を足す

テストを書く module の build ファイルに足す。version catalog があるプロジェクトでは、版と座標を catalog に置く。

```kotlin
dependencies {
    testImplementation("io.kotest:kotest-runner-junit5:<版>")
    testImplementation("io.kotest:kotest-assertions-core:<版>")
}
```

版は、Maven Central の `io.kotest:kotest-runner-junit5` の最新の安定版を調べて使う。

## Step 2: JUnit Platform を有効にする

```kotlin
tasks.withType<Test>().configureEach {
    useJUnitPlatform()
}
```

- JUnit 4 で書かれたテストが残る module では、JUnit Platform を有効にすると既存のテストが実行されなくなる。`org.junit.vintage:junit-vintage-engine` を `testRuntimeOnly` に足して、両方が走るようにする
  - vintage の版は、kotest が連れてくる JUnit Platform にそろえる。`./gradlew <module>:dependencies --configuration testRuntimeClasspath` で `junit-platform-engine` の版 (`1.x.y`) を見て、`junit-vintage-engine` は `5.x.y` を使う
- 既存のテストを kotest に書き換えるのは別の作業である。ユーザーが求めたときだけ行う

## Step 3: 動くことを確かめる

FreeSpec のテストを 1 つ足し、テストの task を実行する。テスト名は日本語で、何を保証するかを書く (`kotest-free-spec`)。

```kotlin
import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.shouldBe

class CalcTest : FreeSpec({
    "add" - {
        "2 つの数を足した結果になる" {
            add(a = 1, b = 2) shouldBe 3
        }
    }
})
```

- テストの結果で、足したテストが実行された数に入っていることを確かめる。0 件のまま成功していたら、JUnit Platform が有効になっていない
- 一度わざと期待値を変えて、落ちることも確かめる
- 既存のテストの数が減っていないことを確かめる

`setup_report.py report` で `kotest` が `ok` になることを確かめる。
