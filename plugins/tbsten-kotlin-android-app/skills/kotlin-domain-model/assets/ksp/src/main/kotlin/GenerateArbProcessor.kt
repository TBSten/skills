// 配置先: KSP processor モジュール (例: :domain:model:testing:processor) の src/main/kotlin
package com.example.domain.model.testing.processor // TODO: package

import com.google.devtools.ksp.processing.CodeGenerator
import com.google.devtools.ksp.processing.Dependencies
import com.google.devtools.ksp.processing.KSPLogger
import com.google.devtools.ksp.processing.Resolver
import com.google.devtools.ksp.processing.SymbolProcessor
import com.google.devtools.ksp.processing.SymbolProcessorEnvironment
import com.google.devtools.ksp.processing.SymbolProcessorProvider
import com.google.devtools.ksp.symbol.ClassKind
import com.google.devtools.ksp.symbol.KSAnnotated
import com.google.devtools.ksp.symbol.KSClassDeclaration
import com.google.devtools.ksp.symbol.KSType
import com.squareup.kotlinpoet.ClassName
import com.squareup.kotlinpoet.MemberName
import com.squareup.kotlinpoet.ksp.toClassName
import com.squareup.kotlinpoet.ksp.writeTo

/** The KSP option that names the `GenerateArb` annotation (its fully qualified name). */
const val GenerateArbAnnotationOption = "kotlinDomainModel.generateArb"

/** Creates [GenerateArbProcessor]. Registered in META-INF/services. */
class GenerateArbProcessorProvider : SymbolProcessorProvider {
    override fun create(environment: SymbolProcessorEnvironment): SymbolProcessor =
        GenerateArbProcessor(
            codeGenerator = environment.codeGenerator,
            logger = environment.logger,
            annotationName = environment.options[GenerateArbAnnotationOption],
        )
}

/**
 * Writes `fun Owner.{type}Arb(...): Arb<Type>` for every type listed in `@GenerateArb` on an object, and for the
 * domain models those types use. See the KDoc of `GenerateArb` for what the parameters default to.
 */
class GenerateArbProcessor(
    private val codeGenerator: CodeGenerator,
    private val logger: KSPLogger,
    private val annotationName: String?,
) : SymbolProcessor {
    private var done = false

    override fun process(resolver: Resolver): List<KSAnnotated> {
        if (done) return emptyList()
        done = true
        if (annotationName == null) {
            logger.error(
                message = "kotlin-domain-model: the KSP option '$GenerateArbAnnotationOption' is not set. " +
                    "Add ksp { arg(\"$GenerateArbAnnotationOption\", \"<package>.GenerateArb\") } " +
                    "to the build file of the module that uses @GenerateArb.",
            )
            return emptyList()
        }
        val samples = findSamples(resolver = resolver)
        resolver.getSymbolsWithAnnotation(annotationName = annotationName)
            .filterIsInstance<KSClassDeclaration>()
            .forEach { owner ->
                generate(
                    owner = owner,
                    samples = samples,
                )
            }
        return emptyList()
    }

    private fun generate(
        owner: KSClassDeclaration,
        samples: Map<String, SamplesObject>,
    ) {
        if (owner.classKind != ClassKind.OBJECT) {
            logger.error(
                message = "kotlin-domain-model: @GenerateArb must be put on an object.",
                symbol = owner,
            )
            return
        }
        val file = ArbFunctionGenerator(
            owner = owner,
            graph = TypeGraph(samples = samples),
            logger = logger,
        ).generate(types = annotatedTypes(owner = owner)) ?: return
        file.writeTo(
            codeGenerator = codeGenerator,
            dependencies = Dependencies(
                aggregating = true,
                sources = listOfNotNull(owner.containingFile).toTypedArray(),
            ),
        )
    }

    private fun annotatedTypes(owner: KSClassDeclaration): List<KSClassDeclaration> {
        val annotation = owner.annotations.firstOrNull { annotation ->
            annotation.annotationType.resolve().declaration.qualifiedName?.asString() == annotationName
        } ?: return emptyList()
        val types = when (val value = annotation.arguments.firstOrNull { it.name?.asString() == "types" }?.value) {
            is List<*> -> value.filterIsInstance<KSType>()
            is KSType -> listOf(value)
            else -> emptyList()
        }
        return types.map { it.declaration }.filterIsInstance<KSClassDeclaration>()
    }

    /** `{Type}Samples` objects that implement `ArbFactory`, by the qualified name of the type. */
    private fun findSamples(resolver: Resolver): Map<String, SamplesObject> =
        resolver.getAllFiles()
            .flatMap { it.declarations }
            .filterIsInstance<KSClassDeclaration>()
            .filter { it.classKind == ClassKind.OBJECT && it.simpleName.asString().endsWith(suffix = "Samples") }
            .mapNotNull(::samplesObject)
            .associateBy { it.model }

    private fun samplesObject(samples: KSClassDeclaration): SamplesObject? {
        val arbFactory = samples.superTypes
            .map { it.resolve() }
            .firstOrNull { it.declaration.simpleName.asString() == "ArbFactory" }
            ?: return null
        val model = arbFactory.arguments.firstOrNull()?.type?.resolve()?.declaration?.qualifiedName?.asString()
            ?: return null
        return SamplesObject(
            model = model,
            className = samples.toClassName(),
            arb = MemberName(
                packageName = arbFactory.declaration.packageName.asString(),
                simpleName = "arb",
            ),
        )
    }
}

/** A `{Type}Samples` object of the model [model] (qualified name) and the `arb()` extension next to `ArbFactory`. */
class SamplesObject(
    val model: String,
    val className: ClassName,
    val arb: MemberName,
)
