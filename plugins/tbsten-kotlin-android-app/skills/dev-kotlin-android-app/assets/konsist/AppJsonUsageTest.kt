package {{package}}

import com.lemonappdev.konsist.api.Konsist
import com.lemonappdev.konsist.api.declaration.KoFileDeclaration
{{testImport}}

/**
 * JSON を読み書きする所が、ライブラリ標準の `Json` や Ktor の既定の `json()` ではなく、`AppJson` を使っているかを見る。
 *
 * 次の 2 つは使ってよい。
 *
 * - 型としての `Json` (`class Api(private val json: Json)` など)
 * - AppJson を元に作る `Json(AppJson) { }`
 */
{{testClass}}

/** 見ない場所 (project root からのパスの先頭)。build のコードは、アプリの module にある AppJson を使えない。 */
private val ExcludedPaths = listOf(
    "buildSrc/",
    "build-logic/",
)

private fun assertNoLibraryJson() {
    val uses = Konsist
        .scopeFromProject()
        .files
        .filterNot { file -> file.isExcluded() }
        .flatMap { file -> file.libraryJsonUses() }

    if (uses.isNotEmpty()) throw AssertionError(failureMessage(uses))
}

private fun KoFileDeclaration.isExcluded(): Boolean {
    val declaresAppJson = properties(includeNested = false).any { property -> property.name == "AppJson" }
    if (declaresAppJson) return true

    val relativePath = projectPath
        .replace(
            oldChar = '\\',
            newChar = '/',
        )
        .removePrefix("/")
    return ExcludedPaths.any(relativePath::startsWith)
}

private fun KoFileDeclaration.libraryJsonUses(): List<String> {
    val code = text.codeOnly()
    val offsets = libraryJsonNames(code).flatMap(code::valueUsesOf) + ktorDefaultUses(code)
    val lines = text.lines()
    return offsets
        .map { offset -> code.take(offset).count { char -> char == '\n' } }
        .distinct()
        .sorted()
        .map { line -> "file://$path:${line + 1}  ${lines[line].trim()}" }
}

// ---- kotlinx.serialization の Json

private const val JsonPackage = "kotlinx.serialization.json"

/** このファイルで標準の `Json` を指す名前 (`import … as` の別名も)。import も完全修飾名も無ければ空。 */
private fun KoFileDeclaration.libraryJsonNames(code: String): Set<String> = buildSet {
    imports.forEach { import ->
        if (import.name == "$JsonPackage.Json") add(import.alias?.name ?: "Json")
        if (import.isWildcard && import.name.removeSuffix(".*") == JsonPackage) add("Json")
    }
    if (FullyQualifiedJson in code) add(FullyQualifiedJson)
}

private const val FullyQualifiedJson = "$JsonPackage.Json"

/** [name] を値として使っている位置。型として書いた所と、ほかの Json を元に作る `Json(AppJson) { }` は除く。 */
private fun String.valueUsesOf(name: String): List<Int> {
    val derived = Regex("""^\s*\(\s*(?:from\s*=\s*)?+(?!(?:${Regex.escape(name)}|DefaultJson)\b)\w+""")
    return Regex("""(?<![\w.])${Regex.escape(name)}\b""")
        .findAll(this)
        .filterNot { match ->
            val before = take(match.range.first).takeLast(LookAround)
            val after = drop(match.range.last + 1).take(LookAround)
            TypeBefore.containsMatchIn(before) || TypeAfter.containsMatchIn(after) || derived.containsMatchIn(after)
        }
        .map { match -> match.range.first }
        .toList()
}

private const val LookAround = 200

/** `json: Json`・`List<Json>`・`is Json`・`fun Json.decode()` のように、直前を見れば型と分かる書き方。 */
private val TypeBefore = Regex("""(?:(?<![:?]):|<|\b(?:is|as|in|out)\??|\b(?:fun|val|var)(?:\s*<[^>]*>)?)\s*$""")

/** `Json?`・`Json::class`・`Map<String, Json>`・`Json.() -> Unit`・`(Json) -> Unit` のように、直後を見れば型と分かる書き方。 */
private val TypeAfter = Regex("""^(?:\?(?!\.)|::class\b|\s*>|\.\(|[^()\n]*\)\s*->)""")

// ---- Ktor の既定の Json

private const val KtorJsonPackage = "io.ktor.serialization.kotlinx.json"

/** `json()` のように Json を渡さない呼び出し (Ktor の DefaultJson が使われる) と、DefaultJson を直接使っている位置。 */
private fun KoFileDeclaration.ktorDefaultUses(code: String): List<Int> {
    if (imports.none { import -> import.name.startsWith(KtorJsonPackage) }) return emptyList()
    return KtorDefaultUse
        .findAll(code)
        .map { match -> match.range.first }
        .toList()
}

private val KtorDefaultUse = Regex(
    """(?<![\w.])(?<!fun )(?:json|jsonIo)\(\s*(?:contentType\b[^()]*(?:\([^()]*\)[^()]*)?)?\)|(?<![\w.])DefaultJson\b""",
)

// ---- 文字列・コメントを除いたコード

private val CommentOrString = Regex(
    listOf(
        "\"\"\"[\\s\\S]*?\"\"\"",
        "\"[^\"\\\\\\n]*+(?:\\\\.[^\"\\\\\\n]*+)*+\"",
        "'[^'\\\\\\n]*+(?:\\\\.[^'\\\\\\n]*+)*+'",
        "`[^`\\n]*`",
        "/\\*[\\s\\S]*?\\*/",
        "//[^\\n]*",
        "(?m:^[ \\t]*import[ \\t][^\\n]*)",
    ).joinToString("|"),
)

private val StringTemplate = Regex("""\$\{[^}]*""")

/** 文字列・コメント・import を消す。文字列の中の `${ }` は残し、行番号が変わらないよう改行も残す。 */
private fun String.codeOnly(): String = CommentOrString.replace(this) { match ->
    val source = match.value
    val templates = StringTemplate
        .findAll(if (source.startsWith('"')) source else "")
        .flatMap { template -> template.range }
        .toSet()
    source.filterIndexed { index, char -> char == '\n' || index in templates }
}

private fun failureMessage(uses: List<String>): String = """
    |ライブラリ標準の Json ではなく AppJson を使う (${uses.size} か所)
    |${uses.joinToString("\n|") { use -> "  $use" }}
    |
    |直し方:
    |  - Json.encodeToString(…) / Json.decodeFromString(…) → AppJson.encodeToString(…) / AppJson.decodeFromString(…)
    |  - Json { … } → AppJson。設定を変えたい所だけ Json(AppJson) { … }
    |  - Ktor の json() → json(AppJson)
""".trimMargin()
