---
name: kotlin-tuple
description: >
  Generates type-safe Tuple utilities for Kotlin and Kotlin Multiplatform projects.
  Creates Tuple data classes, tupleOf factories, toList conversion, KSerializer for kotlinx.serialization, type-safe awaitAll, a Result-returning awaitAllCatching, and allNotNullOrNull in one go.
  Use when requested: "add Tuple", "generate tupleOf", "type-safe Tuple", "type-safe awaitAll",
  "add allNotNullOrNull", "await multiple Deferred with type safety",
  "run parallel tasks without one failure cancelling the rest", "awaitAll returning Result",
  "null-check multiple nullable values at once".
  For Kotlin/KMP projects where Pair/Triple is not enough for multi-element grouping.
metadata:
  status: Experimental
  group: Kotlin / Android アプリ開発
  dev-kotlin-android-app: on-demand
---

# Kotlin Tuple Utility Generation Skill

Generates type-safe Tuple utilities for Kotlin/KMP projects. The bundled setup script (`scripts/setup.py`) installs a Gradle script plugin whose `generateTuple` task writes the code — on demand by default, or on every compile if the user wants.

## Usage

Before generating code, confirm the following with the user in **a single message**.

### Confirmation Items

1. **Target module** (for multi-module projects, which module to generate into)
   - Analyze the project structure and suggest a candidate module
   - Ask the user to confirm or specify a different module
2. **Package name and output directory**
   - Infer from the module's existing package structure and suggest a candidate
   - Ask the user to confirm or specify a different package name
3. **Maximum Tuple size** (default: 20, supported range: 4–99)
   - Ask: "Generate Tuple0–TupleN (default: 20)? Enter a different number to change."
4. **File types to generate** (default: all)
   - Let the user select (multiple choice):
     - [x] `Tuple.kt` + `TupleFactory.kt` — Tuple data classes and tupleOf factories (required, always generated)
     - [x] `TupleToList.kt` — `toList()` extension functions
     - [x] `AbstractTupleSerializer.kt` + `TupleSerializer.kt` — KSerializer for kotlinx.serialization
     - [x] `AwaitAll.kt` — Type-safe awaitAll (fail-fast, takes `Deferred`)
     - [x] `AwaitAllCatching.kt` — `Result`-returning awaitAll: takes `suspend () -> T` blocks so one failure does not cancel the rest
     - [x] `TupleResult.kt` — `allSuccessOrNull()` / `allSuccessOrFailure()` for a Tuple of `Result`
     - [x] `AllNotNullOrNull.kt` — allNotNullOrNull utility
5. **When to generate** (default: on demand)
   - On demand (default): written into `<source set>/kotlin/<package>/` only when `generateTuple` is run, and committed
   - On every compile (`--auto-generate`): written into `build/generated/` before each compile, not committed. Pick this only when the user asks for it

### Skipping Confirmation

When the user's intent is clear, skip the confirmation and proceed directly with default settings:
- "デフォルトで" / "デフォルト設定で" / "with default settings"
- "全部入りで" / "全部生成して" / "generate all"
- Arguments explicitly specify target module, package, and options

### ARGUMENTS の処理

スキルが `ARGUMENTS` パラメータを受け取った場合：
- ARGUMENTS の値は **デフォルト値** として扱う（対象モジュール、パッケージ名、オプション等の推定に使用）
- ユーザメッセージで明示的に指定された値がある場合は、**ユーザメッセージを優先** する
- ARGUMENTS とユーザメッセージが矛盾する場合は、ユーザメッセージの指定に従う

### Output Directory

The setup script picks the source set (`commonMain` for KMP, `main` for JVM) and writes into `src/<source set>/kotlin/<package path>/` (on demand) or `build/generated/` (on every compile). Only pick the module and package; do not compute paths.

### Example Confirmation Message

```
I'll generate Tuple utilities. Let me confirm the following:

1. Target module: **shared** (detected)
   → Enter a different module name if needed

2. Package: `com.example.tuple` (detected)
   Output: `shared/src/commonMain/kotlin/com/example/tuple/`
   → Enter a different package name if needed

3. Max Tuple size: **20** (default)
   → Enter a number to change

4. Files to generate:
   - [x] Tuple.kt + TupleFactory.kt (required)
   - [x] TupleToList.kt (toList() conversion)
   - [x] AbstractTupleSerializer.kt + TupleSerializer.kt (kotlinx.serialization support)
   - [x] AwaitAll.kt (type-safe awaitAll)
   - [x] AwaitAllCatching.kt (Result-returning awaitAll; partial failures stay isolated)
   - [x] TupleResult.kt (allSuccessOrNull / allSuccessOrFailure)
   - [x] AllNotNullOrNull.kt (null-safety utility)
   → Uncheck any you don't need

5. Generation: **on demand** (`./gradlew :shared:generateTuple`, output committed)
   → Say "on every compile" to regenerate automatically instead

OK to proceed?
```

## Generation Method: Set Up the Bundled Gradle Script Plugin

**Do NOT write Tuple code by hand, and do NOT read, modify, or reimplement the scripts — run them as-is.**
The generator is `assets/kotlin-tuple.gradle.kts` (installed into the project by `scripts/setup.py`). Its output for package `com.example.tuple` and N = 20 is byte-identical to `example/` (checked in CI).

Verified module types: Kotlin/JVM and Kotlin Multiplatform, Kotlin DSL only. For an Android-only module or a Groovy `build.gradle`, tell the user it is not supported yet instead of improvising.

### Step-by-step

1. **Run the setup script** with the confirmed settings (`${CLAUDE_SKILL_DIR}` is the directory of this SKILL.md):
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/setup.py" \
     --module-dir <MODULE_DIR> \
     --package <USER_PACKAGE> \
     --max <N> \
     --parts <PARTS>
   ```
   - Add `--auto-generate` only when the user chose generation on every compile
   - `--parts` は確認項目 4 の選択結果をカンマ区切りで渡す（全ファイル選択時は `--parts` ごと省略してよい）:

     | Selected files | parts value |
     |---|---|
     | Tuple.kt + TupleFactory.kt (required) | `tuple,factory` — always generated even if omitted |
     | TupleToList.kt | `tolist` |
     | AbstractTupleSerializer.kt + TupleSerializer.kt | `serializer` |
     | AwaitAll.kt | `awaitall` |
     | AwaitAllCatching.kt | `awaitcatching` |
     | TupleResult.kt | `result` |
     | AllNotNullOrNull.kt | `allnotnull` |
   - `--source-set` defaults to `auto` (`commonMain` for KMP, `main` for JVM). Pass it only when the script asks (plugins applied through a convention plugin)
   - It is idempotent: rerun with new values to change the settings. It rewrites only its own marked block at the end of `build.gradle.kts`
2. **Handle the result** by exit code (the last stdout line is JSON):

   | Exit | `status` | What to do |
   |---|---|---|
   | 0 | `ok` | Success. Keep the JSON (`files`, `existing`, `staleFiles`, `requiredDependencies`, `generateTask`) for the next steps |
   | 3 | `ACTION_REQUIRED` | Pre-existing Tuple definitions were found in the module (`existing` lists the paths). Nothing was changed. Stop and ask the user whether to: (a) keep both — rerun with `--ignore-existing`, (b) use a different package, or (c) cancel. Never pick one yourself — when the user is away, change no file and end with this question and the paths |
   | 2 | — | The target files already exist. Confirm with the user that `generateTuple` may overwrite them, then rerun with `--force` (keep `--ignore-existing` if it was needed) |
   | 1 | — | Invalid arguments or unsupported project. Follow the `FIX:` line on stderr — do not edit the script |
3. **Verify and add dependencies** in `build.gradle.kts` for each entry of `requiredDependencies`:
   不足している場合は追加し、追加したことをユーザに通知する。
   - `kotlinx-serialization plugin` が未設定 → plugins に `kotlin("plugin.serialization") version "<Kotlin plugin と同じ版>"`（version catalog なら id `org.jetbrains.kotlin.plugin.serialization`、`version.ref` は Kotlin の版）
   - `kotlinx-serialization-json` / `kotlinx-coroutines-core` が未設定 → `org.jetbrains.kotlinx:<名前>:<版>` を `commonMain.dependencies`（KMP）または `dependencies`（JVM）に追加。版はプロジェクトの version catalog・既存の kotlinx 依存に合わせ、無ければその Kotlin に対応する最新の版にする
4. **Generate and compile**:
   - On demand (default): run `./gradlew <generateTask>` first, then compile
   - `--auto-generate`: just compile; the task runs before compilation
   - JVM: `./gradlew :<module>:compileKotlin`. KMP: `./gradlew :<module>:compileKotlinJvm` (or the compile task of a target the project has)
   - If errors occur, show them to the user; do not edit the generated files or the script plugin
5. **Completion message** — 以下のテンプレートに従って出力する:
    ```
    ## 生成完了

    **パッケージ**: `<package>`
    **生成**: <手動 — `./gradlew <generateTask>` で作り直す。生成物はコミットする / 自動 — compile のたびに build/generated へ。コミットしない>

    ### 生成ファイル
    - Tuple.kt
    - TupleFactory.kt
    - ...

    ### 依存関係
    - [変更なし / 追加: kotlinx-serialization plugin, kotlinx-serialization-json, ...]

    ### 既存 Tuple パッケージ
    - [なし / `<package1>`, `<package2>`, ... — 不要であれば削除を検討してください]

    ### 使わなくなったファイル
    - [なし / `staleFiles` のパス — 部品を外したので削除を検討してください]

    ### ビルド結果
    - [SUCCESS / FAILED — エラー内容]
    ```
    - Step 1 の setup.py が検出した既存 Tuple 定義（JSON の `existing` のうち `insideTarget` が false のもの）を **必ず** 報告する

### Why This Approach

- The Tuple utilities are ~3,100 lines of fully regular, repetitive Kotlin — exactly what a deterministic generator produces better than an AI: zero context consumption, no trim/extend mistakes, any N from 4 to 99
- `example/` remains the golden reference: `scripts/kotlin-tuple/check/run.sh` in the skills repository verifies that the Gradle generator reproduces it byte-for-byte（メンテナ用）
- The reference `.md` files ([tuple-to-list.md](./tuple-to-list.md), [tuple-serializer.md](./tuple-serializer.md), [await-all.md](./await-all.md), [await-all-catching.md](./await-all-catching.md), [tuple-result.md](./tuple-result.md), [all-not-null-or-null.md](./all-not-null-or-null.md)) document the code patterns for human readers — they are NOT needed during generation
