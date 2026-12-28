---
id: ktlint-editorconfig
tags: [general]
category: project
detect: review
summary: 書式は ktlint と .editorconfig に任せる。足りない設定を提案する
---

# ktlint-editorconfig

- 書式は ktlint と `.editorconfig` に任せ、手で書式を指摘しない。プロジェクトに ktlint があれば、その結果を優先する
- プロジェクトの `.editorconfig` を読み、次の設定が無ければレビューの最後に足すよう提案する (スタイルのルールと lint を一致させるため)

```editorconfig
[*]
insert_final_newline = true

[*.{kt,kts}]
ij_kotlin_allow_trailing_comma = true
ij_kotlin_allow_trailing_comma_on_call_site = true
ij_kotlin_name_count_to_use_star_import = 2147483647
ij_kotlin_name_count_to_use_star_import_for_members = 2147483647
ktlint_function_naming_ignore_when_annotated_with = Composable
ktlint_property_naming_constant_naming = pascal_case
```

- `.editorconfig` が無いプロジェクトでは、上をそのまま新規作成するよう提案する
