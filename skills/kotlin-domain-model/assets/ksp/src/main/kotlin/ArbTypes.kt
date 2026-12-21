// 配置先: KSP processor モジュール (例: :domain:model:testing:processor) の src/main/kotlin
package com.example.domain.model.testing.processor // TODO: package

import com.google.devtools.ksp.symbol.ClassKind
import com.google.devtools.ksp.symbol.KSClassDeclaration
import com.google.devtools.ksp.symbol.KSType
import com.google.devtools.ksp.symbol.Modifier
import com.squareup.kotlinpoet.ClassName
import com.squareup.kotlinpoet.MemberName

internal val ArbClass = ClassName(
    "io.kotest.property",
    "Arb",
)
private const val ArbitraryPackage = "io.kotest.property.arbitrary"
internal val Arbitrary = arbitraryMember(name = "arbitrary")
internal val OrNull = arbitraryMember(name = "orNull")
internal val EnumArb = arbitraryMember(name = "enum")
internal val Constant = arbitraryMember(name = "constant")
internal val Choose = arbitraryMember(name = "choose")
internal val MapArb = arbitraryMember(name = "map")

/** Types with a ready-made Arb in kotest-property: qualified name -> the `Arb.xxx()` function. Keep in step with scaffold_samples.py. */
internal val Builtins = mapOf(
    "kotlin.String" to "string",
    "kotlin.Int" to "int",
    "kotlin.Long" to "long",
    "kotlin.Short" to "short",
    "kotlin.Byte" to "byte",
    "kotlin.Double" to "double",
    "kotlin.Float" to "float",
    "kotlin.Boolean" to "boolean",
    "kotlin.Char" to "char",
    "kotlin.UInt" to "uInt",
    "kotlin.ULong" to "uLong",
    "kotlin.UShort" to "uShort",
    "kotlin.UByte" to "uByte",
    "kotlin.time.Duration" to "duration",
    "kotlin.time.Instant" to "kotlinInstant",
    "java.time.Instant" to "javaInstant",
    "java.time.LocalDate" to "localDate",
    "java.time.LocalDateTime" to "localDateTime",
    "java.time.LocalTime" to "localTime",
    "java.time.OffsetDateTime" to "offsetDateTime",
    "java.time.ZonedDateTime" to "zonedDateTime",
    "java.time.Period" to "period",
    "java.time.Year" to "year",
    "java.time.YearMonth" to "yearMonth",
    "java.util.UUID" to "uuid",
    "java.math.BigDecimal" to "bigDecimal",
)

/** Collections whose Arb is built from the Arbs of the elements: qualified name -> the `Arb.xxx(...)` function. */
internal val Collections = mapOf(
    "kotlin.collections.List" to "list",
    "kotlin.collections.Set" to "set",
    "kotlin.collections.Map" to "map",
)

internal fun arbitraryMember(name: String): MemberName =
    MemberName(
        packageName = ArbitraryPackage,
        simpleName = name,
    )

internal val KSClassDeclaration.qualifiedNameText: String?
    get() = qualifiedName?.asString()

internal val KSClassDeclaration.isSealed: Boolean
    get() = Modifier.SEALED in modifiers

internal val KSClassDeclaration.isValueClass: Boolean
    get() = Modifier.VALUE in modifiers || Modifier.INLINE in modifiers

/**
 * What the processor knows about the model types: which have a `{Type}Samples`, which can get an Arb with every
 * parameter defaulted, and which refer back to another type.
 */
internal class TypeGraph(
    private val samples: Map<String, SamplesObject>,
) {
    fun samplesOf(declaration: KSClassDeclaration): SamplesObject? =
        declaration.qualifiedNameText?.let(samples::get)

    fun hasSamples(declaration: KSClassDeclaration): Boolean = samplesOf(declaration = declaration) != null

    /** True when an Arb of [declaration] can be generated with every parameter defaulted. */
    fun isGeneratable(
        declaration: KSClassDeclaration,
        visited: MutableSet<String> = mutableSetOf(),
    ): Boolean {
        val name = declaration.qualifiedNameText ?: return false
        if (name in Builtins || samples.containsKey(name)) return true
        if (name in visited || declaration.typeParameters.isNotEmpty()) return false
        visited += name
        return when {
            declaration.classKind == ClassKind.ENUM_CLASS || declaration.classKind == ClassKind.OBJECT -> true
            declaration.isSealed -> declaration.getSealedSubclasses().toList().let { subclasses ->
                subclasses.isNotEmpty() && subclasses.all { subclass ->
                    isGeneratable(
                        declaration = subclass,
                        visited = visited,
                    )
                }
            }

            declaration.classKind == ClassKind.CLASS -> declaration.primaryConstructor?.parameters.orEmpty().all { parameter ->
                isTypeGeneratable(
                    type = parameter.type.resolve(),
                    visited = visited,
                )
            } && declaration.primaryConstructor != null

            else -> false
        }
    }

    private fun isTypeGeneratable(
        type: KSType,
        visited: MutableSet<String>,
    ): Boolean {
        val declaration = type.declaration
        val name = declaration.qualifiedName?.asString() ?: return false
        if (name in Collections) {
            return type.arguments.all { argument ->
                val argumentType = argument.type?.resolve() ?: return false
                isTypeGeneratable(
                    type = argumentType,
                    visited = visited,
                )
            }
        }
        return declaration is KSClassDeclaration && isGeneratable(
            declaration = declaration,
            visited = visited,
        )
    }

    /** True when [type] reaches [target] through constructor parameters, collection elements or sealed subclasses. */
    fun refersTo(
        type: KSClassDeclaration,
        target: KSClassDeclaration,
        visited: MutableSet<String> = mutableSetOf(),
    ): Boolean {
        val name = type.qualifiedNameText ?: return false
        if (name == target.qualifiedNameText) return true
        if (name in Builtins || name in visited) return false
        visited += name
        val children = when {
            type.isSealed -> type.getSealedSubclasses().toList()
            else -> type.primaryConstructor?.parameters.orEmpty().flatMap { parameter ->
                declarationsIn(type = parameter.type.resolve())
            }
        }
        return children.any { child ->
            refersTo(
                type = child,
                target = target,
                visited = visited,
            )
        }
    }

    private fun declarationsIn(type: KSType): List<KSClassDeclaration> {
        val own = listOf(type.declaration).filterIsInstance<KSClassDeclaration>()
        val arguments = type.arguments.flatMap { argument ->
            argument.type?.resolve()?.let(::declarationsIn).orEmpty()
        }
        return own + arguments
    }
}
