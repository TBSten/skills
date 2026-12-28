package {{package}}

import kotlinx.serialization.modules.SerializersModule

/**
 * [AppJson] に登録する serializer。使う側のプロパティには `@Contextual` を付ける。
 *
 * kotlinx-datetime・`kotlin.time`・`kotlin.uuid`・uri-kmp の型は自分で serializer を持つので、登録しなくてよい。
 * `TimeZone` だけは持たない (読む端末が同じ ID を知っているとは限らないため)。`id` を String で持つ。
 */
val AppSerializersModule: SerializersModule = SerializersModule {
    // 自分で serializer を持たない型の serializer をここに足す
}
