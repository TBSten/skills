package {{package}}

import kotlinx.collections.immutable.ImmutableList
import kotlinx.collections.immutable.ImmutableMap
import kotlinx.collections.immutable.ImmutableSet
import kotlinx.collections.immutable.toImmutableList
import kotlinx.collections.immutable.toImmutableMap
import kotlinx.collections.immutable.toImmutableSet
import kotlinx.serialization.KSerializer
import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.builtins.MapSerializer
import kotlinx.serialization.builtins.SetSerializer
import kotlinx.serialization.descriptors.SerialDescriptor
import kotlinx.serialization.encoding.Decoder
import kotlinx.serialization.encoding.Encoder
import kotlinx.serialization.modules.SerializersModule

/** kotlinx-collections-immutable の型を、普通の List・Set・Map と同じ JSON で読み書きする (ライブラリは serializer を持たない)。 */
val ImmutableCollectionsModule: SerializersModule = SerializersModule {
    contextual(ImmutableList::class) { args -> immutableListSerializer(args[0]) }
    contextual(ImmutableSet::class) { args -> immutableSetSerializer(args[0]) }
    contextual(ImmutableMap::class) { args ->
        immutableMapSerializer(
            key = args[0],
            value = args[1],
        )
    }
}

private fun <T> immutableListSerializer(element: KSerializer<T>): KSerializer<ImmutableList<T>> =
    ListSerializer(element).mapped(serialName = "ImmutableList") { list -> list.toImmutableList() }

private fun <T> immutableSetSerializer(element: KSerializer<T>): KSerializer<ImmutableSet<T>> =
    SetSerializer(element).mapped(serialName = "ImmutableSet") { set -> set.toImmutableSet() }

private fun <K, V> immutableMapSerializer(
    key: KSerializer<K>,
    value: KSerializer<V>,
): KSerializer<ImmutableMap<K, V>> {
    val base = MapSerializer(
        keySerializer = key,
        valueSerializer = value,
    )
    return base.mapped(serialName = "ImmutableMap") { map -> map.toImmutableMap() }
}

/** 読むときだけ [transform] を通す serializer。[Immutable] は [Base] の一種なので、書くときはそのまま渡せる。 */
private fun <Base, Immutable : Base> KSerializer<Base>.mapped(
    serialName: String,
    transform: (Base) -> Immutable,
): KSerializer<Immutable> {
    val base = this
    return object : KSerializer<Immutable> {
        override val descriptor: SerialDescriptor = SerialDescriptor(
            serialName = serialName,
            original = base.descriptor,
        )

        override fun serialize(
            encoder: Encoder,
            value: Immutable,
        ) = base.serialize(
            encoder = encoder,
            value = value,
        )

        override fun deserialize(decoder: Decoder): Immutable = transform(base.deserialize(decoder))
    }
}
