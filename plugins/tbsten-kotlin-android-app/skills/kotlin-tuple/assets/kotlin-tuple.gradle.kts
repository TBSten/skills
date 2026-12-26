// 型安全な Tuple ユーティリティ (Tuple / tupleOf / toList / KSerializer / awaitAll / awaitAllCatching / allNotNullOrNull / TupleResult) を
// 生成する Gradle script plugin。kotlin-tuple skill (https://github.com/TBSten/skills) が置いたファイル。手で書き換えず、skill の setup script で置き直す。
//
// 使う側 (モジュールの build.gradle.kts) で extra に設定を入れてから apply する:
//   extra["kotlinTuple.package"] = "com.example.tuple"   // 生成するコードの package (必須)
//   extra["kotlinTuple.maxSize"] = 20                    // Tuple0..TupleN の N (4..99、省略時 20)
//   extra["kotlinTuple.parts"] = "tuple,factory,tolist"  // 生成する部品 (省略時すべて。tuple,factory は必ず入る)
//   extra["kotlinTuple.sourceSet"] = "main"              // 生成先の source set (省略時 main)
//   extra["kotlinTuple.autoGenerate"] = false            // true: compile のたびに build/generated へ生成 (省略時 false)
//   apply(from = rootProject.file("gradle/kotlin-tuple.gradle.kts"))
//
// autoGenerate = false (既定): `./gradlew :<module>:generateTuple` を叩いたときだけ
//   src/<sourceSet>/kotlin/<package>/ に書く。生成物はコミットする。
// autoGenerate = true: build/generated/kotlinTuple/kotlin に書き、build.gradle.kts 側で
//   kotlin.sourceSets[<sourceSet>].kotlin.srcDir(tasks.named("generateTuple")) とつなぐ。生成物はコミットしない。
//
// 生成物は skill の example/ (package com.example.tuple・N = 20) と 1 バイトも違わないことを CI で確かめている。

abstract class GenerateTupleTask : DefaultTask() {
    @get:Input
    abstract val packageName: Property<String>

    @get:Input
    abstract val maxSize: Property<Int>

    @get:Input
    abstract val parts: ListProperty<String>

    /** autoGenerate = true のときの出力先 (中身はタスクが毎回作り直す)。 */
    @get:OutputDirectory
    @get:Optional
    abstract val generatedDir: DirectoryProperty

    /** autoGenerate = false のときの出力先 (src の中の package ディレクトリ。選んだ部品のファイルだけを書く)。 */
    @get:Internal
    abstract val sourcePackageDir: DirectoryProperty

    @TaskAction
    fun generate() {
        val pkg = packageName.get()
        val max = maxSize.get()
        require(max in 4..99) { "kotlinTuple.maxSize must be in 4..99 (was $max)" }
        val unknown = parts.get().filterNot { it in ALL_PARTS }
        require(unknown.isEmpty()) { "unknown kotlinTuple.parts: $unknown (valid: $ALL_PARTS)" }
        val selected = ALL_PARTS.filter { it in parts.get() || it in REQUIRED_PARTS }
        val dir = when {
            generatedDir.isPresent -> generatedDir.get().asFile.also { it.deleteRecursively() }.resolve(pkg.replace('.', '/'))
            sourcePackageDir.isPresent -> sourcePackageDir.get().asFile
            else -> throw GradleException("generateTuple has no output (set generatedDir or sourcePackageDir)")
        }
        dir.mkdirs()
        for (part in selected) {
            for ((fileName, content) in render(part, pkg, max)) {
                dir.resolve(fileName).writeText(content)
            }
        }
    }

    private fun render(part: String, pkg: String, max: Int): List<Pair<String, String>> = when (part) {
        "tuple" -> listOf("Tuple.kt" to genTuple(pkg, max))
        "factory" -> listOf("TupleFactory.kt" to genFactory(pkg, max))
        "tolist" -> listOf("TupleToList.kt" to genToList(pkg, max))
        "serializer" -> listOf(
            "AbstractTupleSerializer.kt" to genAbstractSerializer(pkg, max),
            "TupleSerializer.kt" to genSerializer(pkg, max),
        )
        "awaitall" -> listOf("AwaitAll.kt" to genAwaitAll(pkg, max))
        "awaitcatching" -> listOf("AwaitAllCatching.kt" to genAwaitCatching(pkg, max))
        "allnotnull" -> listOf("AllNotNullOrNull.kt" to genAllNotNull(pkg, max))
        "result" -> listOf("TupleResult.kt" to genResult(pkg, max))
        else -> error("unknown part $part")
    }

    // ------------------------------------------------------------ number words

    private fun ordinal(i: Int): String {
        if (i <= 20) return ORDINALS_1_20[i - 1]
        val tens = i / 10
        val unit = i % 10
        if (unit == 0) return TENS_ORDINAL.getValue(tens)
        val unitOrd = ORDINALS_1_20[unit - 1]
        return TENS_CARDINAL.getValue(tens) + unitOrd.replaceFirstChar { it.uppercase() }
    }

    private fun cardinal(n: Int): String {
        if (n <= 20) return CARDINALS_0_20[n]
        val tens = n / 10
        val unit = n % 10
        if (unit == 0) return TENS_CARDINAL.getValue(tens)
        return TENS_CARDINAL.getValue(tens) + "-" + CARDINALS_0_20[unit]
    }

    private fun ords(n: Int): List<String> = (1..n).map { ordinal(it) }

    private fun types(n: Int): String = (0 until n).joinToString(", ") { "A$it" }

    private fun headerOf(n: Int): String = when (n) {
        2 -> "// Tuple2 (= Pair)"
        3 -> "// Tuple3 (= Triple)"
        else -> "// Tuple$n"
    }

    private fun List<String>.joinParts(): String = joinToString("\n\n") + "\n"

    // ------------------------------------------------------------ Tuple.kt

    private fun genTuple(pkg: String, max: Int): String {
        val parts = mutableListOf(
            """
            |/**
            | * Type-safe Tuple data classes for Kotlin.
            | *
            | * Provides [Tuple0] through [Tuple$max] for grouping multiple values with distinct types.
            | * [Tuple2] and [Tuple3] are typealiases for [Pair] and [Triple] respectively.
            | *
            | * @see tupleOf Factory functions to create Tuple instances.
            | */
            |package $pkg
            """.trimMargin(),
            """
            |/**
            | * A tuple with zero elements.
            | */
            |data object Tuple0 {
            |    override fun toString(): String = "()"
            |}
            """.trimMargin(),
            """
            |/**
            | * A tuple with one element.
            | */
            |data class Tuple1<A0>(
            |    val first: A0,
            |) {
            |    override fun toString(): String = "(${'$'}first)"
            |}
            """.trimMargin(),
            """
            |/**
            | * A tuple with two elements. Typealias for [Pair].
            | */
            |typealias Tuple2<A0, A1> = Pair<A0, A1>
            """.trimMargin(),
            """
            |/**
            | * A tuple with three elements. Typealias for [Triple].
            | */
            |typealias Tuple3<A0, A1, A2> = Triple<A0, A1, A2>
            """.trimMargin(),
        )
        for (n in 4..max) {
            val props = (0 until n).joinToString("\n") { "    val ${ordinal(it + 1)}: A$it," }
            val toString = ords(n).joinToString(", ") { "$$it" }
            parts += "/**\n * A tuple with ${cardinal(n)} elements.\n */\n" +
                "data class Tuple$n<${types(n)}>(\n$props\n) {\n" +
                "    override fun toString(): String = \"($toString)\"\n}"
        }
        return parts.joinParts()
    }

    // ------------------------------------------------------------ TupleFactory.kt

    private fun genFactory(pkg: String, max: Int): String {
        val parts = mutableListOf(
            """
            |/**
            | * Factory functions for creating Tuple instances.
            | *
            | * Provides overloaded [tupleOf] functions for 0 to $max elements.
            | *
            | * Usage:
            | * ```kotlin
            | * val empty = tupleOf()                    // Tuple0
            | * val single = tupleOf(1)                  // Tuple1<Int>
            | * val pair = tupleOf("a", 2)              // Tuple2<String, Int> (= Pair)
            | * val quad = tupleOf(1, "a", true, 3.14)  // Tuple4<Int, String, Boolean, Double>
            | * ```
            | */
            |package $pkg
            """.trimMargin(),
            "/** Creates a [Tuple0] (empty tuple). */\nfun tupleOf(): Tuple0 = Tuple0",
            "/** Creates a [Tuple1] with a single element. */\n" +
                "fun <A0> tupleOf(first: A0): Tuple1<A0> = Tuple1(first)",
            "/** Creates a [Tuple2] (= [Pair]) with two elements. */\n" +
                "fun <A0, A1> tupleOf(first: A0, second: A1): Tuple2<A0, A1> = Tuple2(first, second)",
            "fun <A0, A1, A2> tupleOf(first: A0, second: A1, third: A2): " +
                "Tuple3<A0, A1, A2> = Tuple3(first, second, third)",
        )
        for (n in 4..max) {
            val params = (0 until n).joinToString(", ") { "${ordinal(it + 1)}: A$it" }
            val args = ords(n).joinToString(", ")
            parts += "fun <${types(n)}> tupleOf($params): Tuple$n<${types(n)}> =\n    Tuple$n($args)"
        }
        return parts.joinParts()
    }

    // ------------------------------------------------------------ TupleToList.kt

    private fun genToList(pkg: String, max: Int): String {
        val parts = mutableListOf(
            """
            |/**
            | * Extension functions to convert Tuple instances to [List].
            | *
            | * Each [toList] function uses an upper-bound type parameter `Base` so that
            | * the returned list has the most specific common supertype of all elements.
            | *
            | * Usage:
            | * ```kotlin
            | * val list: List<Int> = tupleOf(1, 2, 3).toList()         // [1, 2, 3]
            | * val mixed: List<Any> = tupleOf(1, "a", true).toList()    // [1, "a", true]
            | * ```
            | */
            |package $pkg
            """.trimMargin(),
            "/** Converts a [Tuple0] to an empty list. */\n" +
                "fun Tuple0.toList(): List<Nothing> = emptyList()",
            "/** Converts a [Tuple1] to a single-element list. */\n" +
                "fun <Base, A0 : Base> Tuple1<A0>.toList(): List<Base> = listOf(first)",
            "/** Converts a [Tuple2] to a two-element list. */\n" +
                "fun <Base, A0 : Base, A1 : Base> Tuple2<A0, A1>.toList(): List<Base> = " +
                "listOf(first, second)",
        )
        for (n in 3..max) {
            val bounds = (0 until n).joinToString(", ") { "A$it : Base" }
            parts += "fun <Base, $bounds> Tuple$n<${types(n)}>.toList(): List<Base> = listOf(${ords(n).joinToString(", ")})"
        }
        return parts.joinParts()
    }

    // ------------------------------------------------------------ AbstractTupleSerializer.kt

    private fun genAbstractSerializer(pkg: String, max: Int): String {
        val rows = ords(max).map { "\"$it\"" }.chunked(5).joinToString("\n") { "    " + it.joinToString(", ") + "," }
        return """
            |// NOTE: @file:OptIn must appear before the package declaration.
            |@file:OptIn(
            |    kotlinx.serialization.InternalSerializationApi::class,
            |    kotlinx.serialization.ExperimentalSerializationApi::class,
            |)
            |
            |/**
            | * Abstract base class for Tuple serializers.
            | *
            | * Provides common [KSerializer] logic (descriptor building, serialize, deserialize)
            | * so that each concrete [TupleNSerializer][Tuple4Serializer] only needs to implement
            | * [toValues] and [fromValues].
            | *
            | * @param T The Tuple type to serialize.
            | * @param name The serial name used in the descriptor (e.g., "Tuple4").
            | * @param serializers The element serializers in order.
            | * @param elementNames The element names in order (e.g., "first", "second", ...).
            | */
            |package $pkg
            |
            |import kotlinx.serialization.KSerializer
            |import kotlinx.serialization.descriptors.SerialDescriptor
            |import kotlinx.serialization.descriptors.StructureKind
            |import kotlinx.serialization.descriptors.buildSerialDescriptor
            |import kotlinx.serialization.encoding.CompositeDecoder
            |import kotlinx.serialization.encoding.Decoder
            |import kotlinx.serialization.encoding.Encoder
            |import kotlinx.serialization.encoding.decodeStructure
            |import kotlinx.serialization.encoding.encodeStructure
            |
            |abstract class AbstractTupleSerializer<T>(
            |    name: String,
            |    private val serializers: Array<KSerializer<*>>,
            |    elementNames: Array<String>,
            |) : KSerializer<T> {
            |
            |    override val descriptor: SerialDescriptor =
            |        buildSerialDescriptor(name, StructureKind.LIST) {
            |            serializers.forEachIndexed { index, serializer ->
            |                element(elementNames[index], serializer.descriptor)
            |            }
            |        }
            |
            |    /** Extracts the tuple's element values as an ordered array. */
            |    protected abstract fun toValues(value: T): Array<Any?>
            |
            |    /** Constructs a tuple instance from an ordered array of decoded values. */
            |    protected abstract fun fromValues(values: Array<Any?>): T
            |
            |    override fun serialize(encoder: Encoder, value: T) {
            |        val values = toValues(value)
            |        encoder.encodeStructure(descriptor) {
            |            serializers.forEachIndexed { index, serializer ->
            |                @Suppress("UNCHECKED_CAST")
            |                encodeSerializableElement(
            |                    descriptor, index, serializer as KSerializer<Any?>, values[index],
            |                )
            |            }
            |        }
            |    }
            |
            |    override fun deserialize(decoder: Decoder): T =
            |        decoder.decodeStructure(descriptor) {
            |            val values = arrayOfNulls<Any?>(serializers.size)
            |            while (true) {
            |                val index = decodeElementIndex(descriptor)
            |                if (index == CompositeDecoder.DECODE_DONE) break
            |                if (index in serializers.indices) {
            |                    @Suppress("UNCHECKED_CAST")
            |                    values[index] = decodeSerializableElement(
            |                        descriptor, index, serializers[index] as KSerializer<Any?>,
            |                    )
            |                } else {
            |                    error("Unexpected index: ${'$'}index")
            |                }
            |            }
            |            fromValues(values)
            |        }
            |}
            |
            |/** Ordinal element names used by all Tuple serializers. */
            |internal val TUPLE_ELEMENT_NAMES = arrayOf(
            |$rows
            |)
            |
        """.trimMargin()
    }

    // ------------------------------------------------------------ TupleSerializer.kt

    private fun genSerializer(pkg: String, max: Int): String {
        val provides = if (max == 4) "[Tuple4Serializer]" else "[Tuple4Serializer]\u2013[Tuple${max}Serializer]"
        val parts = mutableListOf(
            """
            |// NOTE: @file:OptIn must appear before the package declaration.
            |@file:OptIn(
            |    kotlinx.serialization.InternalSerializationApi::class,
            |    kotlinx.serialization.ExperimentalSerializationApi::class,
            |)
            |
            |/**
            | * [KSerializer] implementations for Tuple types to support kotlinx.serialization.
            | *
            | * Each Tuple is serialized as a JSON array (e.g., `[1, "hello", true]`).
            | *
            | * **Note**: [Tuple2] (= [Pair]) and [Tuple3] (= [Triple]) already have built-in serializers
            | * in kotlinx.serialization, so no custom serializer is provided for them.
            | *
            | * Provides: [Tuple0Serializer], [Tuple1Serializer], $provides.
            | *
            | * @see AbstractTupleSerializer Common serialization logic shared by all Tuple serializers.
            | */
            |package $pkg
            |
            |import kotlinx.serialization.KSerializer
            |import kotlinx.serialization.descriptors.SerialDescriptor
            |import kotlinx.serialization.descriptors.StructureKind
            |import kotlinx.serialization.descriptors.buildSerialDescriptor
            |import kotlinx.serialization.encoding.Decoder
            |import kotlinx.serialization.encoding.Encoder
            |import kotlinx.serialization.encoding.decodeStructure
            |import kotlinx.serialization.encoding.encodeStructure
            """.trimMargin(),
            """
            |/**
            | * Serializer for [Tuple0]. Serializes as an empty JSON array `[]`.
            | */
            |object Tuple0Serializer : KSerializer<Tuple0> {
            |    override val descriptor: SerialDescriptor =
            |        buildSerialDescriptor("Tuple0", StructureKind.LIST)
            |
            |    override fun serialize(encoder: Encoder, value: Tuple0) {
            |        encoder.encodeStructure(descriptor) {}
            |    }
            |
            |    override fun deserialize(decoder: Decoder): Tuple0 =
            |        decoder.decodeStructure(descriptor) { Tuple0 }
            |}
            """.trimMargin(),
            "// Tuple2 (= Pair) and Tuple3 (= Triple) have built-in serializers in kotlinx.serialization.",
            """
            |/**
            | * Serializer for [Tuple1]. Serializes as a single-element JSON array `[value]`.
            | *
            | * @param serializer0 Serializer for the first element.
            | */
            |class Tuple1Serializer<A0>(
            |    serializer0: KSerializer<A0>,
            |) : AbstractTupleSerializer<Tuple1<A0>>(
            |    "Tuple1", arrayOf(serializer0), TUPLE_ELEMENT_NAMES.sliceArray(0..0),
            |) {
            |    override fun toValues(value: Tuple1<A0>): Array<Any?> = arrayOf(value.first)
            |
            |    @Suppress("UNCHECKED_CAST")
            |    override fun fromValues(values: Array<Any?>): Tuple1<A0> =
            |        tupleOf(values[0] as A0)
            |}
            """.trimMargin(),
        )
        for (n in 4..max) {
            val ctorLines = (0 until n).map { "serializer$it: KSerializer<A$it>" }
                .chunked(2).joinToString("\n") { "    " + it.joinToString(", ") + "," }
            val arr = (0 until n).joinToString(", ") { "serializer$it" }
            val vals = ords(n).joinToString(", ") { "value.$it" }
            val casts = (0 until n).joinToString(", ") { "values[$it] as A$it" }
            val t = types(n)
            parts += "class Tuple${n}Serializer<$t>(\n$ctorLines\n" +
                ") : AbstractTupleSerializer<Tuple$n<$t>>(\n" +
                "    \"Tuple$n\", arrayOf($arr),\n" +
                "    TUPLE_ELEMENT_NAMES.sliceArray(0..${n - 1}),\n" +
                ") {\n" +
                "    override fun toValues(value: Tuple$n<$t>): Array<Any?> =\n" +
                "        arrayOf($vals)\n" +
                "\n" +
                "    @Suppress(\"UNCHECKED_CAST\")\n" +
                "    override fun fromValues(values: Array<Any?>): Tuple$n<$t> =\n" +
                "        tupleOf($casts)\n" +
                "}"
        }
        return parts.joinParts()
    }

    // ------------------------------------------------------------ AwaitAll.kt

    private fun genAwaitAll(pkg: String, max: Int): String {
        val parts = mutableListOf(
            """
            |/**
            | * Type-safe [awaitAll] functions for multiple [Deferred] values.
            | *
            | * Unlike `kotlinx.coroutines.awaitAll` which returns `List<T>` (requiring a common type),
            | * these overloads preserve each element's distinct type by returning a Tuple.
            | *
            | * Usage:
            | * ```kotlin
            | * val (name, age, active) = awaitAll(
            | *     async { fetchName() },    // Deferred<String>
            | *     async { fetchAge() },     // Deferred<Int>
            | *     async { fetchActive() },  // Deferred<Boolean>
            | * )
            | * // name: String, age: Int, active: Boolean
            | * ```
            | *
            | * Every overload has a Tuple receiver form, so a Tuple of [Deferred] can be awaited directly:
            | * ```kotlin
            | * val (name, age, active) = tupleOf(
            | *     async { fetchName() },
            | *     async { fetchAge() },
            | *     async { fetchActive() },
            | * ).awaitAll()
            | * ```
            | */
            |package $pkg
            |
            |import kotlinx.coroutines.Deferred
            """.trimMargin(),
        )
        for (n in 1..max) {
            val params = (0 until n).joinToString("\n") { "    ${ordinal(it + 1)}: Deferred<A$it>," }
            val awaits = ords(n).joinToString(", ") { "$it.await()" }
            var body = "suspend fun <${types(n)}> awaitAll(\n$params\n): Tuple$n<${types(n)}> = tupleOf($awaits)"
            if (n == 1) body = "/**\n * Awaits a single [Deferred] and wraps the result in a [Tuple1].\n */\n$body"
            parts += body
            val deferredTypes = (0 until n).joinToString(", ") { "Deferred<A$it>" }
            parts += "suspend fun <${types(n)}> Tuple$n<$deferredTypes>.awaitAll(): Tuple$n<${types(n)}> = awaitAll(${ords(n).joinToString(", ")})"
        }
        return parts.joinParts()
    }

    // ------------------------------------------------------------ AllNotNullOrNull.kt

    private fun genAllNotNull(pkg: String, max: Int): String {
        val parts = mutableListOf(
            """
            |/**
            | * Null-safety utilities for Tuple types.
            | *
            | * Provides [allNotNullOrNull] as both top-level functions and extension functions.
            | * Returns a non-nullable Tuple if all elements are non-null, or `null` if any element is null.
            | *
            | * Uses the `val x = x ?: return null` early-return pattern for consistency and readability.
            | *
            | * Usage:
            | * ```kotlin
            | * val name: String? = ...
            | * val age: Int? = ...
            | * val result: Tuple2<String, Int>? = allNotNullOrNull(name, age)
            | * // or
            | * val result2: Tuple2<String, Int>? = tupleOf(name, age).allNotNullOrNull()
            | * ```
            | */
            |package $pkg
            """.trimMargin(),
            """
            |/**
            | * Returns a [Tuple1] if [first] is non-null, or `null` otherwise.
            | */
            |fun <A0 : Any> allNotNullOrNull(first: A0?): Tuple1<A0>? =
            |    tupleOf(first).allNotNullOrNull()
            |
            |/**
            | * Returns a non-nullable [Tuple1] if all elements are non-null, or `null` if any element is null.
            | */
            |fun <A0 : Any> Tuple1<A0?>.allNotNullOrNull(): Tuple1<A0>? {
            |    val first = first ?: return null
            |    return tupleOf(first)
            |}
            """.trimMargin(),
        )
        for (n in 2..max) {
            val bounds = (0 until n).joinToString(", ") { "A$it : Any" }
            val params = (0 until n).joinToString(", ") { "${ordinal(it + 1)}: A$it?" }
            val nullableTypes = (0 until n).joinToString(", ") { "A$it?" }
            val args = ords(n).joinToString(", ")
            // The golden example indents the first `val` with 8 spaces for n >= 6 (4 spaces for n <= 5).
            val valLines = (0 until n).joinToString("\n") { i ->
                val o = ordinal(i + 1)
                val indent = if (i == 0 && n >= 6) "        " else "    "
                "${indent}val $o = $o ?: return null"
            }
            parts += "${headerOf(n)}\n\n" +
                "fun <$bounds> allNotNullOrNull($params): Tuple$n<${types(n)}>? =\n" +
                "    tupleOf($args).allNotNullOrNull()\n" +
                "\n" +
                "fun <$bounds> Tuple$n<$nullableTypes>.allNotNullOrNull(): Tuple$n<${types(n)}>? {\n" +
                "$valLines\n" +
                "    return tupleOf($args)\n" +
                "}"
        }
        return parts.joinParts()
    }

    // ------------------------------------------------------------ AwaitAllCatching.kt

    private fun genAwaitCatching(pkg: String, max: Int): String {
        val parts = mutableListOf(
            """
            |/**
            | * Type-safe [awaitAllCatching] functions that never fail as a whole.
            | *
            | * Every block runs concurrently and its outcome is captured in a [Result], so a failure in one
            | * block neither cancels the others nor propagates out of [awaitAllCatching]. The caller decides
            | * what a partial failure means.
            | *
            | * The parameters are `suspend () -> T` blocks rather than `Deferred` values on purpose: a
            | * `Deferred` created by the caller's `async` cancels its parent scope when it fails, which makes
            | * per-element recovery impossible. Creating the coroutines inside this function is what keeps the
            | * failures isolated.
            | *
            | * [CancellationException] is always rethrown, so cancelling the surrounding coroutine still works.
            | *
            | * Usage:
            | * ```kotlin
            | * val (name, age, active) = awaitAllCatching(
            | *     { fetchName() },    // Result<String>
            | *     { fetchAge() },     // Result<Int>
            | *     { fetchActive() },  // Result<Boolean>
            | * )
            | * name.onFailure { log(it) }
            | * val resolvedAge = age.getOrDefault(0)
            | * ```
            | *
            | * The Tuple receiver form needs `suspend {}` literals, because a bare `{ ... }` passed to
            | * `tupleOf` would be inferred as a non-suspending function type:
            | * ```kotlin
            | * val (name, age) = tupleOf(
            | *     suspend { fetchName() },
            | *     suspend { fetchAge() },
            | * ).awaitAllCatching()
            | * ```
            | *
            | * `allSuccessOrNull()` / `allSuccessOrFailure()` (TupleResult.kt) collapse the returned Tuple of
            | * [Result] back into a single value.
            | */
            |package $pkg
            |
            |import kotlinx.coroutines.CancellationException
            |import kotlinx.coroutines.async
            |import kotlinx.coroutines.coroutineScope
            """.trimMargin(),
            """
            |/**
            | * Runs [block] and captures its outcome in a [Result].
            | *
            | * Unlike [runCatching], [CancellationException] is rethrown instead of being captured as a
            | * failure, so structured concurrency is preserved.
            | */
            |private suspend fun <T> runCatchingCancellable(block: suspend () -> T): Result<T> =
            |    try {
            |        Result.success(block())
            |    } catch (e: CancellationException) {
            |        throw e
            |    } catch (e: Throwable) {
            |        Result.failure(e)
            |    }
            """.trimMargin(),
        )
        for (n in 1..max) {
            val params = (0 until n).joinToString("\n") { "    ${ordinal(it + 1)}: suspend () -> A$it," }
            val resultTypes = (0 until n).joinToString(", ") { "Result<A$it>" }
            val vals = ords(n).joinToString("\n") { "    val ${it}Deferred = async { runCatchingCancellable($it) }" }
            val awaits = ords(n).joinToString(", ") { "${it}Deferred.await()" }
            var body = "suspend fun <${types(n)}> awaitAllCatching(\n$params\n): Tuple$n<$resultTypes> = coroutineScope {\n" +
                "$vals\n    tupleOf($awaits)\n}"
            if (n == 1) body = "/**\n * Runs a single block and wraps its outcome in a [Tuple1] of [Result].\n */\n$body"
            parts += body
            val lambdaTypes = (0 until n).joinToString(", ") { "suspend () -> A$it" }
            parts += "suspend fun <${types(n)}> Tuple$n<$lambdaTypes>.awaitAllCatching(): Tuple$n<$resultTypes> =\n" +
                "    awaitAllCatching(${ords(n).joinToString(", ")})"
        }
        return parts.joinParts()
    }

    // ------------------------------------------------------------ TupleResult.kt

    private fun genResult(pkg: String, max: Int): String {
        val parts = mutableListOf(
            """
            |/**
            | * Utilities for collapsing a Tuple of [Result] values into a single value.
            | *
            | * Designed to pair with `awaitAllCatching` (AwaitAllCatching.kt), which returns
            | * `TupleN<Result<A0>, ..>`, but works with any Tuple of [Result] -- for example one built from
            | * [runCatching].
            | *
            | * Unlike `Result.getOrNull()`, a successful `null` value is preserved: only [Result.isFailure]
            | * decides whether the whole Tuple collapses.
            | *
            | * Usage:
            | * ```kotlin
            | * val results: Tuple2<Result<String>, Result<Int>> = tupleOf(
            | *     runCatching { parseName() },
            | *     runCatching { parseAge() },
            | * )
            | *
            | * val values: Tuple2<String, Int>? = results.allSuccessOrNull()
            | * val single: Result<Tuple2<String, Int>> = results.allSuccessOrFailure()
            | * ```
            | */
            |package $pkg
            """.trimMargin(),
        )
        for (n in 1..max) {
            val resultTypes = (0 until n).joinToString(", ") { "Result<A$it>" }
            val nullArgs = ords(n).joinToString("\n") { "        $it.getOrElse { return null }," }
            val failArgs = ords(n).joinToString("\n") { "            $it.getOrElse { return Result.failure(it) }," }
            var orNull = "fun <${types(n)}> Tuple$n<$resultTypes>.allSuccessOrNull(): Tuple$n<${types(n)}>? {\n" +
                "    return tupleOf(\n$nullArgs\n    )\n}"
            var orFailure = "fun <${types(n)}> Tuple$n<$resultTypes>.allSuccessOrFailure(): Result<Tuple$n<${types(n)}>> {\n" +
                "    return Result.success(\n        tupleOf(\n$failArgs\n        ),\n    )\n}"
            if (n == 1) {
                orNull = "/**\n * Returns the success values as a [Tuple1], or `null` if the element is a failure.\n */\n$orNull"
                orFailure = "/**\n * Returns the success values as a [Tuple1], or the failure itself.\n */\n$orFailure"
            } else {
                orNull = "${headerOf(n)}\n\n$orNull"
            }
            parts += orNull
            parts += orFailure
        }
        return parts.joinParts()
    }

    companion object {
        val ALL_PARTS = listOf("tuple", "factory", "tolist", "serializer", "awaitall", "awaitcatching", "allnotnull", "result")
        val REQUIRED_PARTS = listOf("tuple", "factory")

        private val ORDINALS_1_20 = listOf(
            "first", "second", "third", "fourth", "fifth",
            "sixth", "seventh", "eighth", "ninth", "tenth",
            "eleventh", "twelfth", "thirteenth", "fourteenth", "fifteenth",
            "sixteenth", "seventeenth", "eighteenth", "nineteenth", "twentieth",
        )
        private val CARDINALS_0_20 = listOf(
            "zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
            "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
            "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
        )
        private val TENS_CARDINAL = mapOf(
            2 to "twenty", 3 to "thirty", 4 to "forty", 5 to "fifty",
            6 to "sixty", 7 to "seventy", 8 to "eighty", 9 to "ninety",
        )
        private val TENS_ORDINAL = mapOf(
            2 to "twentieth", 3 to "thirtieth", 4 to "fortieth", 5 to "fiftieth",
            6 to "sixtieth", 7 to "seventieth", 8 to "eightieth", 9 to "ninetieth",
        )
    }
}

fun kotlinTupleSetting(key: String): Any? = extra.properties["kotlinTuple.$key"]

val kotlinTuplePackage: String = kotlinTupleSetting("package")?.toString()
    ?: throw GradleException(
        "extra[\"kotlinTuple.package\"] is not set. Set it in build.gradle.kts before apply(from = .../kotlin-tuple.gradle.kts).",
    )
val kotlinTupleAutoGenerate: Boolean = kotlinTupleSetting("autoGenerate")?.toString()?.toBoolean() ?: false
val kotlinTupleSourceSet: String = kotlinTupleSetting("sourceSet")?.toString() ?: "main"

tasks.register<GenerateTupleTask>("generateTuple") {
    group = "build"
    description = "Generates type-safe Tuple utilities (Tuple0..TupleN and the selected helpers)."
    packageName.set(kotlinTuplePackage)
    maxSize.set(kotlinTupleSetting("maxSize")?.toString()?.toInt() ?: 20)
    parts.set(
        kotlinTupleSetting("parts")?.toString()?.split(",")?.map { it.trim() }?.filter { it.isNotEmpty() }
            ?: GenerateTupleTask.ALL_PARTS,
    )
    if (kotlinTupleAutoGenerate) {
        generatedDir.set(layout.buildDirectory.dir("generated/kotlinTuple/kotlin"))
    } else {
        sourcePackageDir.set(layout.projectDirectory.dir("src/$kotlinTupleSourceSet/kotlin/${kotlinTuplePackage.replace('.', '/')}"))
        // 手動生成は src に書くだけで出力を宣言しないので、叩けば毎回作り直す
        outputs.upToDateWhen { false }
    }
}
