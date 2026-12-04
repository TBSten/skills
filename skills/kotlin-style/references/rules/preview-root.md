---
id: preview-root
aliases: [preview-scope]
tags: [compose]
detect: script
summary: Preview は = PreviewRoot { } で包み、中でテーマを包まない。値は stringParameter などで interactive preview から変えられるようにする
---

# preview-root

- Preview 関数は式本体で `= PreviewRoot { ... }` と書く。テーマ・Preview 用のダミーの依存・interactive preview 用の操作パネルなど、Preview だけのテコ入れを `PreviewRoot` の 1 箇所に集める
- `PreviewRoot` の中で `AppTheme { }` などのテーマをもう一度包まない。テーマは `PreviewRoot` が当てる
- `PreviewRoot` のブロックのレシーバ `PreviewRootScope` で、値を interactive preview から変えられるようにする
  - 文字列は `stringParameter(既定値, hints = listOf("名前" to 値, ...))`。空文字・長い文字列など、崩れやすい値を `hints` に並べる
  - Boolean は `booleanParameter("名前")`
  - コールバックは `event("onClick")`、値を受け取るものは `valueEvent<String>("onValueChange")`。呼ばれたことがパネルに出る。`{}` を渡さない
  - 静的な Preview では既定値で描かれる。パネルは Preview の下に畳んで出し、押すと開く
- 値の組み合わせを一覧で並べたいなら `@PreviewParameter` と `NamedPreviewParameterProvider` を使う (`named-preview-parameter-provider`)。1 つの Preview の中で触って確かめたい値は `stringParameter` などにする
- `PreviewRoot` が無いプロジェクトでは、プロジェクトの UI モジュールに下の実装を足し、`AppTheme` をプロジェクトのテーマに置き換える。`PreviewScope` など別名のものが既にあれば、`PreviewRoot` に改名して `PreviewRootScope` の機能を足す
- 同じ形の Preview (Composable を呼んで、引数ごとに `stringParameter` を並べるだけ) がいくつも並んでいたら、KSP などで自動生成する案を提案してよい。提案に留め、プロセッサは勝手に作らない。提案する形は次のとおり
  - Composable に `@GeneratePreviewTemplate` を付けると、`XxxPreviewTemplate` (引数ごとに `stringParameter` などを既定で並べた Preview 本体)・`XxxPreviewParameter`・`XxxPreviewParameterProvider` が生成される
  - `XxxPreviewTemplate` は中で `PreviewRoot` を使う。Preview 側は `@PreviewParameter(XxxPreviewParameterProvider::class)` で受け取り、`= XxxPreviewTemplate(parameter = parameter, text = { stringParameter(...) })` のように、必要な引数だけを `PreviewRootScope` のラムダで上書きする
  - 生成するものは注釈の引数でカスタムできるようにする (例: `@GeneratePreviewTemplate(previewTemplateFunName = "MyButtonPreviewWithHoge")` で関数名を変える。Provider・Parameter の名前、生成するかどうかも同じように指定できるようにする)

```kotlin
@GeneratePreviewTemplate(previewTemplateFunName = "MyButtonPreviewTemplate")
@Composable
fun MyButton(
    text: String,
    enabled: Boolean,
    onClick: () -> Unit,
) { /* ... */ }

@Preview
@Composable
private fun MyButtonPreview(
    @PreviewParameter(MyButtonPreviewParameterProvider::class) parameter: MyButtonPreviewParameter,
) = MyButtonPreviewTemplate(
    parameter = parameter,
    text = { stringParameter(default = "Click me") },
)
```

- script は Preview の本体が `= PreviewRoot {` か `= XxxPreviewTemplate(` で始まるかを見る。見る注釈は `@Preview` と androidx の multipreview (`@PreviewLightDark` / `@PreviewScreenSizes` / `@PreviewFontScale` / `@PreviewDynamicColors`)。プロジェクト独自の multipreview 注釈を付けた関数はレビューで見る

```kotlin
// NG
@Preview
@Composable
private fun MyButtonPreview() {
    AppTheme {
        MyButton(
            text = "Click me",
            enabled = true,
            onClick = {},
        )
    }
}

// OK
@Preview
@Composable
private fun MyButtonPreview() = PreviewRoot {
    MyButton(
        text = stringParameter(
            default = "Click me",
            hints = listOf(
                "Default" to "Click me",
                "Empty" to "",
                "Long" to "abcdefghijklmnopqrstuvwxyz".repeat(10),
            ),
        ),
        enabled = booleanParameter(name = "enabled"),
        onClick = event(name = "onClick"),
    )
}
```

## 実装

```kotlin
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/**
 * Wraps every preview: applies the app theme and gives [PreviewRootScope],
 * whose parameters and events can be changed and seen in interactive preview.
 */
@Composable
fun PreviewRoot(
    content: @Composable PreviewRootScope.() -> Unit,
) {
    val scope = remember { PreviewRootScope() }
    // プロジェクトのテーマに置き換える。Preview 側ではテーマを包まない
    AppTheme {
        Surface {
            Column {
                Box {
                    scope.content()
                }
                PreviewControlPanel(scope = scope)
            }
        }
    }
}

@Stable
class PreviewRootScope internal constructor() {
    internal val controls = mutableStateListOf<PreviewControl>()
    internal val events = mutableStateListOf<String>()

    /** A text that can be typed or picked from [hints] (label to value) in interactive preview. */
    @Composable
    fun stringParameter(
        default: String,
        hints: List<Pair<String, String>> = emptyList(),
        name: String = "text",
    ): String {
        val control = remember {
            PreviewControl.Text(
                name = name,
                default = default,
                hints = hints,
            )
        }
        Register(control = control)
        return control.value
    }

    /** A flag that can be switched in interactive preview. */
    @Composable
    fun booleanParameter(
        name: String,
        default: Boolean = true,
    ): Boolean {
        val control = remember {
            PreviewControl.Toggle(
                name = name,
                default = default,
            )
        }
        Register(control = control)
        return control.value
    }

    /** A callback that shows its calls in the panel instead of doing nothing. */
    fun event(name: String): () -> Unit = { events += name }

    /** [event] for a callback that takes a value; the value is shown with the name. */
    fun <T> valueEvent(name: String): (T) -> Unit = { value -> events += "$name($value)" }

    @Composable
    private fun Register(control: PreviewControl) {
        DisposableEffect(control) {
            controls += control
            onDispose { controls -= control }
        }
    }
}

internal sealed interface PreviewControl {
    val name: String

    class Text(
        override val name: String,
        default: String,
        val hints: List<Pair<String, String>>,
    ) : PreviewControl {
        var value by mutableStateOf(default)
    }

    class Toggle(
        override val name: String,
        default: Boolean,
    ) : PreviewControl {
        var value by mutableStateOf(default)
    }
}

@Composable
private fun PreviewControlPanel(scope: PreviewRootScope) {
    if (scope.controls.isEmpty() && scope.events.isEmpty()) return
    var expanded by remember { mutableStateOf(false) }
    Column(modifier = Modifier.fillMaxWidth()) {
        Text(
            text = buildString {
                append(if (expanded) "▼ " else "▶ ")
                append("Preview controls")
                scope.events.lastOrNull()?.let { last ->
                    append(" · ")
                    append(last)
                    append(" ×")
                    append(scope.events.count { it == last })
                }
            },
            style = MaterialTheme.typography.labelMedium,
            modifier = Modifier
                .fillMaxWidth()
                .clickable { expanded = !expanded }
                .padding(all = 8.dp),
        )
        if (expanded) {
            Column(
                verticalArrangement = Arrangement.spacedBy(space = 8.dp),
                modifier = Modifier.padding(all = 8.dp),
            ) {
                scope.controls.forEach { control ->
                    ControlRow(control = control)
                }
                scope.events.takeLast(n = 5).asReversed().forEach { event ->
                    Text(
                        text = event,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            }
        }
    }
}

@Composable
private fun ControlRow(control: PreviewControl) {
    when (control) {
        is PreviewControl.Text -> Column {
            OutlinedTextField(
                value = control.value,
                onValueChange = { control.value = it },
                label = { Text(text = control.name) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Row(
                horizontalArrangement = Arrangement.spacedBy(space = 4.dp),
                modifier = Modifier.horizontalScroll(state = rememberScrollState()),
            ) {
                control.hints.forEach { (label, value) ->
                    TextButton(onClick = { control.value = value }) {
                        Text(text = if (control.value == value) "✓ $label" else label)
                    }
                }
            }
        }

        is PreviewControl.Toggle -> Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                text = control.name,
                modifier = Modifier.width(width = 120.dp),
            )
            Switch(
                checked = control.value,
                onCheckedChange = { control.value = it },
            )
        }
    }
}
```
