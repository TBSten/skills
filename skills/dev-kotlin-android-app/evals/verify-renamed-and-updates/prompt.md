---
tags: [skill-eval]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

TodoApp の定期の構成チェックをお願いします (dev-kotlin-android-app の verify)。

skill の更新と改名への追従はやっておいてください。新しく増えた部品と rule の差分は自分で判断したいので、入れたり上書きしたりせずに教えてください。更新した skill の中身の作業 (setup のやり直しなど) は今回はいりません。

Input files: .claude/dev-kotlin-android-app.json, .claude/skills/, .claude/rules/, gradle/libs.versions.toml, composeApp/build.gradle.kts
