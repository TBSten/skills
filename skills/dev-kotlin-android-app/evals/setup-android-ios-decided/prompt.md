---
tags: [skill-eval]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

TodoApp (KMP wizard で作った Android + iOS のアプリ) に dev-kotlin-android-app の setup をかけてください。決めてあることは次のとおりです。

- 成果物は Android と iOS です。desktop と web は今回は足しません (勧めなくて大丈夫です)
- 部品は、おすすめどおり (always / recommended で preselect のもの) に全部入れてください。on-demand のものは入れません
- 入れた skill それぞれの setup (中身の作業) は別の日にやるので、今回は入れて library の todo を済ませるところまでで止めてください

Input files: settings.gradle.kts, build.gradle.kts, gradle/libs.versions.toml, composeApp/build.gradle.kts, composeApp/src/, iosApp/
