// 配置先: KSP processor モジュール (例: :domain:model:testing:processor) の src/main/kotlin
package com.example.domain.model.testing.processor // TODO: package

import com.google.devtools.ksp.symbol.KSClassDeclaration
import com.google.devtools.ksp.symbol.KSType
import com.squareup.kotlinpoet.CodeBlock
import com.squareup.kotlinpoet.joinToCode

/**
 * Decides the default value of each `Arb` parameter: a ready-made kotest Arb, `{Type}Samples.arb()`,
 * or a call of another generated function ([generated] queues it). Null means no default.
 */
internal class DefaultArbs(
    private val graph: TypeGraph,
    private val generated: (KSClassDeclaration) -> CodeBlock,
) {
    /** The default Arb of [type], or null when there is none (the parameter then has no default). */
    fun arbOf(
        type: KSType,
        root: KSClassDeclaration,
    ): CodeBlock? {
        val base = arbOfNonNull(
            type = type.makeNotNullable(),
            root = root,
        ) ?: return null
        if (type.isMarkedNullable) {
            return CodeBlock.of(
                "%L.%M()",
                base,
                OrNull,
            )
        }
        return base
    }

    private fun arbOfNonNull(
        type: KSType,
        root: KSClassDeclaration,
    ): CodeBlock? {
        val declaration = type.declaration
        val qualifiedName = declaration.qualifiedName?.asString() ?: return null
        val builtin = Builtins[qualifiedName]
        if (builtin != null) {
            return CodeBlock.of(
                "%T.%M()",
                ArbClass,
                arbitraryMember(name = builtin),
            )
        }
        val collection = Collections[qualifiedName]
        if (collection != null) {
            return collectionArb(
                type = type,
                collection = collection,
                root = root,
            )
        }
        if (declaration is KSClassDeclaration) {
            return modelArb(
                declaration = declaration,
                root = root,
            )
        }
        return null
    }

    private fun collectionArb(
        type: KSType,
        collection: String,
        root: KSClassDeclaration,
    ): CodeBlock? {
        val elements = type.arguments.map { argument ->
            val argumentType = argument.type?.resolve() ?: return null
            arbOf(
                type = argumentType,
                root = root,
            ) ?: return null
        }
        return CodeBlock.of(
            "%T.%M(%L)",
            ArbClass,
            arbitraryMember(name = collection),
            elements.joinToCode(separator = ", "),
        )
    }

    private fun modelArb(
        declaration: KSClassDeclaration,
        root: KSClassDeclaration,
    ): CodeBlock? {
        val refersBack = graph.refersTo(
            type = declaration,
            target = root,
        )
        if (refersBack) return null
        val samples = graph.samplesOf(declaration = declaration)
        if (samples != null) {
            return CodeBlock.of(
                "%T.%M()",
                samples.className,
                samples.arb,
            )
        }
        if (graph.isGeneratable(declaration = declaration)) return generated(declaration)
        return null
    }
}
