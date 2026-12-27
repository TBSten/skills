#!/usr/bin/env python3
"""Mechanical checks for the kotlin-style skill.

Finds the style violations that a regex can decide on its own (`!!`, `as`, standard
preconditions, `"\\n" +` concatenation, star imports, SCREAMING_SNAKE_CASE `const val`, a CoroutineScope named `scope`, branching on the cause in `invokeOnCompletion { }`, missing final newline, `.invoke(` calls, `if` nested 3 levels deep, `x == a || x == b` instead of `x in setOf(a, b)`, 2+ arguments on one line, file length), plus candidates
marked severity "check" that the reviewer confirms (`else` in a `when` with a subject,
a LaunchedEffect with no known suspend call, a cache class whose name does not say where it stores). Everything that needs
judgement is left to the reviewer.

It also tells the reviewer which rule files to read, so only the rules that apply are loaded:
each rule lives in references/rules/<id>.md with `tags` (general / compose / test / library)
and `detect` (script / candidate / review) in its frontmatter. The output lists ("read") the
review rules whose tags match the target code, plus the candidate rules that fired.
Rules detected by the script alone are not listed: their message is enough.

Usage:
    check_style.py [--json | --show-rules] [--library] PATH...
    check_style.py [--json | --show-rules] [--library] --diff BASE [--repo DIR]
    check_style.py --list-rules

PATH may be a file or a directory (searched for *.kt / *.kts).
--diff reports only findings on lines added since BASE (git diff BASE).
--library adds the library tag even when no build file with explicitApi() is found.
--show-rules prints the bodies of those rules instead of their paths (one call, no extra reads).
--list-rules prints every rule (id, category, tags, detect, summary) grouped by category and exits.
A `SETUP kotlin-style: due=N (...)` line before the last line means the project was never given a setup
report (or the skill changed since) and lacks things the style expects; see setup_report.py.
Exit code: 0 when the check ran (with or without findings), 2 on usage errors.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass

RULES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "rules")
KOTLIN_SUFFIXES = (".kt", ".kts")
SKIP_DIRS = {"build", ".gradle", ".git", ".idea", "generated", "node_modules"}
FILE_LINES_WARN = 300
FILE_LINES_MAX = 500
FUNCTION_BODY_LINES = 30


@dataclass
class Finding:
    rule: str
    path: str
    line: int
    message: str
    snippet: str
    # "error": a violation as found. "check": a candidate the reviewer confirms (e.g. needs the type).
    severity: str = "error"


def sanitize(source: str) -> list[str]:
    """Blank out comments and string contents, keeping line and column positions."""
    out: list[str] = []
    i, n = 0, len(source)
    # Stack of contexts: "code" / "str" / "raw" / "tmpl" (inside ${ } of a string, with brace depth)
    stack: list[list] = [["code", 0]]
    block_depth = 0
    while i < n:
        c = source[i]
        nxt = source[i + 1] if i + 1 < n else ""
        ctx = stack[-1]
        if c == "\n":
            out.append("\n")
            i += 1
            continue
        if block_depth:
            if c == "/" and nxt == "*":
                block_depth += 1
                out.append("  ")
                i += 2
            elif c == "*" and nxt == "/":
                block_depth -= 1
                out.append("  ")
                i += 2
            else:
                out.append(" ")
                i += 1
            continue
        if ctx[0] in ("code", "tmpl"):
            if c == "/" and nxt == "/":
                while i < n and source[i] != "\n":
                    out.append(" ")
                    i += 1
                continue
            if c == "/" and nxt == "*":
                block_depth = 1
                out.append("  ")
                i += 2
                continue
            if source.startswith('"""', i):
                stack.append(["raw", 0])
                out.append('"""')
                i += 3
                continue
            if c == '"':
                stack.append(["str", 0])
                out.append('"')
                i += 1
                continue
            if c == "'":
                j = i + 1
                while j < n and source[j] != "'" and source[j] != "\n":
                    j += 2 if source[j] == "\\" else 1
                out.append("'" + " " * (j - i - 1) + ("'" if j < n and source[j] == "'" else ""))
                i = j + 1 if j < n and source[j] == "'" else j
                continue
            if ctx[0] == "tmpl":
                if c == "{":
                    ctx[1] += 1
                elif c == "}":
                    if ctx[1] == 0:
                        stack.pop()
                        out.append("}")
                        i += 1
                        continue
                    ctx[1] -= 1
            out.append(c)
            i += 1
            continue
        # inside a string
        if ctx[0] == "str" and c == "\\":
            out.append("  " if nxt and nxt != "\n" else " ")
            i += 2 if nxt and nxt != "\n" else 1
            continue
        if c == "$" and nxt == "{":
            stack.append(["tmpl", 0])
            out.append("${")
            i += 2
            continue
        if ctx[0] == "str" and c == '"':
            stack.pop()
            out.append('"')
            i += 1
            continue
        if ctx[0] == "raw" and source.startswith('"""', i):
            # A raw string may end with extra quotes: """abc""""
            j = i + 3
            while j < n and source[j] == '"':
                j += 1
            stack.pop()
            out.append(" " * (j - i - 3) + '"""')
            i = j
            continue
        out.append(" ")
        i += 1
    return "".join(out).split("\n")


RULES_ON_CODE = [
    (
        "no-not-null-assertion",
        re.compile(r"!!"),
        "`!!` is not allowed. Express non-null in the type, or use `?: throw` with a dedicated exception.",
    ),
    (
        "no-unsafe-cast",
        re.compile(r"(?<![\w.])as(?!\?)\s+[\w(@]"),
        "`as` is not allowed. Use `as? T ?: throw <dedicated exception>`.",
    ),
    (
        "const-pascal-case",
        re.compile(r"(?<![\w.])const\s+val\s+(?=[A-Z0-9_]*[A-Z][A-Z0-9_]*\b)[A-Z][A-Z0-9]*_[A-Z0-9_]*\b|(?<![\w.])const\s+val\s+[A-Z][A-Z0-9]+\b"),
        "Name `const val` in PascalCase (e.g. `MaxRetryCount`), not SCREAMING_SNAKE_CASE.",
    ),
    (
        "no-explicit-invoke",
        re.compile(r"(?<!\?)\.invoke\s*\("),
        "Call an operator invoke directly: `useCase(arg = x)`, not `useCase.invoke(x)`.",
    ),
    (
        "prefer-function-reference",
        re.compile(r"\{\s*([\w.]+)\(\s*it\s*\)\s*\}|\{\s*(\w+)\s*->\s*([\w.]+)\(\s*\2\s*\)\s*\}"),
        "The lambda only passes its value on. Use a function reference: `map(::toEntity)`, `?.let(Mapper::toEntity)`.",
    ),
    (
        "less-than-only",
        re.compile(r"(?<=[\w)\]?'\"])\s+>=?\s+(?=[\w(!\-'\"])"),
        "Use only < and <=, ordered as on a number line: `0 <= x && x < max`, not `x >= 0` / `max > x`.",
    ),
    (
        "positive-condition",
        re.compile(r"(?<![\w)\]!])!(?!=|in\b|is\b)\s*[\w(]"),
        "Write the condition in positive form (`isNotEmpty()`, `isEnabled`), not `!x`.",
    ),
    (
        "no-crashing-collection-api",
        re.compile(r"\.(first|last|single|random|reduce|max|min|maxBy|minBy|maxWith|minWith|getValue|elementAt)\s*(\(|\{)"),
        "This call throws when nothing matches. Use the null-returning form: `find { }?.let { }`, "
        "`firstOrNull()`, `maxOrNull()`, `getOrNull()`, ...",
    ),
    (
        "duration-literal",
        re.compile(
            r"(?<![\w.])(delay|withTimeout|withTimeoutOrNull|debounce|sample|timeout)\s*\(\s*[\d_]+L?\s*\)"
            r"|(?<![\w])TimeUnit\.|(?<![\w])Duration\.of[A-Z]"
            r"|(?<![\w])(?:val|var)\s+\w*(?:Millis|Ms|Seconds|Sec)\s*(?::\s*(?:Int|Long))?\s*=\s*[\d_]+L?\b"
        ),
        "Write time as a kotlin.time.Duration literal: `delay(2.seconds)`, `val timeout = 500.milliseconds`.",
    ),
    (
        "operator-plus-minus",
        re.compile(r"^(?!.*\boperator\b).*(?<![\w.])fun\s+(<[^>]*>\s*)?[\w<>?,. ]+\.(plus|minus)\s*\("),
        "An extension named plus / minus should be an `operator fun`, so callers can write `a + b`.",
    ),
    (
        "no-pair-triple",
        re.compile(r"(?<![\w.])(Pair|Triple)\s*[<(]"),
        "Do not pass several values as Pair / Triple. Use a type that names the purpose "
        "(e.g. LocalDateRange) or an Action.",
    ),
    (
        "no-callback-default",
        re.compile(r"(?<![\w.])\w+\s*:\s*(?:@\w+\s+)*\(?\((?:[^()]|\([^()]*\))*\)\s*->\s*[\w.<>?, ]+?\)?\??\s*=\s*(\{|null\b)"),
        "Do not give a callback a default value. Make callers pass it, and write `{ /* why nothing happens */ }` "
        "where nothing should happen.",
    ),
    (
        "android-config-object",
        re.compile(
            r"(?<![\w.])(minSdk|targetSdk|compileSdk|minSdkVersion|targetSdkVersion|compileSdkVersion)\s*[=(]\s*\d"
            r"|(?<![\w.])buildToolsVersion\s*[=(]\s*\""
            r"|(?<![\w.])jvmToolchain\s*\(\s*\d|\bJavaVersion\.VERSION_\d|\bJvmTarget\.JVM_\d"
        ),
        "Settings that change every few years (minSdk, targetSdk, compileSdk, JVM version, ...) belong in "
        "one object in its own file (e.g. AndroidConfig.MinSdk). Do not write the number here.",
    ),
    (
        "no-redundant-suffix",
        re.compile(
            r"(?<![\w.])(?:class|object|interface|typealias)\s+[A-Z]\w*Value\b"
            r"|(?<![\w.])fun\s+(?:<[^>]*>\s*)?(?:[\w.<>?]+\.)?\w+IfNeeded\s*\("
        ),
        "A redundant suffix (`...Value` type, `...IfNeeded` function). Drop it, or nest the name (`DeepLink.Destination`).",
    ),
    (
        "coroutine-scope-name",
        re.compile(
            r"(?<![\w.])scope\s*:\s*CoroutineScope\b"
            r"|(?<![\w.])(?:val|var)\s+scope\s*=\s*(?:rememberCoroutineScope|CoroutineScope|MainScope)\s*\("
        ),
        "Do not name a CoroutineScope `scope`: it drops too much. Name it `coroutineScope`, "
        "or by its role (`applicationScope`, `screenScope`).",
    ),
    (
        "cache-class-name",
        re.compile(
            r"(?<![\w.])(?<!abstract )(?<!sealed )(?<!data )(?<!enum )(?<!annotation )(?:class|object)\s+"
            r"(?!\w*(?:Memory|Storage|Disk|Database|DataStore|SharedPreferences|Redis))(?!Fake|Mock|Stub|No[Oo]p)"
            r"\w*Cache(?:Impl|Manager|Store|DataSource)?\b"
        ),
        "The name of a cache implementation does not say where it stores. Put the place in the name: "
        "`InMemoryUserCache`, `StorageUserCache`. An interface may stay `UserCache`.",
    ),
    (
        "no-println",
        re.compile(r"(?<![\w.])(println|print)\s*\(|\bSystem\.(out|err)\.|\.printStackTrace\s*\(\s*\)"),
        "Do not leave println / print / printStackTrace. Log through the app's own logger interface "
        "so the implementation can be swapped.",
    ),
    (
        "let-null-check",
        re.compile(r"^\s*[\w.]+\?\.let\s*\{"),
        "A `?.let { }` used as a statement for a null check. Write `if (x != null) { ... }` instead.",
    ),
    (
        "minimal-visibility",
        re.compile(r"(?<![\w.])(public|internal)\s+constructor\b"),
        "A public / internal constructor. Confirm callers outside the class really need it; "
        "otherwise make it private and expose a factory or nothing.",
    ),
    (
        "no-star-import",
        re.compile(r"^\s*import\s+[\w.`]+\.\*\s*$"),
        "Star imports are not allowed. Import each name.",
    ),
]

# Line rules whose matches need a look at the call target before they count.
CANDIDATE_LINE_RULES = {
    "no-explicit-invoke",
    "let-null-check",
    "minimal-visibility",
    "no-redundant-suffix",
    "cache-class-name",
}

PRECONDITION = re.compile(r"(?<![\w.])(?<!fun )(check|require|checkNotNull|requireNotNull|error)\s*[({]")
NEWLINE_CONCAT = re.compile(r'\\n"\s*\+|\+\s*"[^"\n]*\\n[^"\n]*"\s*\+')
IMPORT_ALIAS = re.compile(r"^\s*import\s")
# `expanded = !expanded` flips a flag; it is not a condition
TOGGLE = re.compile(r"(?<![\w.])([\w.]+)\s*=\s*!\s*\1(?![\w.(])")
JA = "\u3041-\u3096\u30a1-\u30fa\u30fc\u3005\u4e00-\u9fff"
JA_ASCII_ADJACENT = re.compile(rf"[{JA}](?=[A-Za-z0-9])|[A-Za-z0-9](?=[{JA}])")
CONFIG_DECL = re.compile(r"^\s*(?:(?:public|internal|private)\s+)?(?:const\s+)?val\s+[A-Z]")
MAIN_FUN = re.compile(r"(?<![\w.])fun\s+main\s*\(")
LET_ELSE_RUN = re.compile(r"\?\.let\s*(\{|\()")


# A property holding a lambda is not a parameter with a default. A constructor property ends with `,` or `)`.
PROPERTY_DECL = re.compile(r"^\s*(?:(?:private|internal|public|protected|override)\s+)*va[lr]\s+\w+\s*:.*[^,)\s]\s*$")
PREVIEW_PAIR_API = re.compile(r"Preview(?:ParameterProvider|RootScope|ParameterFactory|ChoiceEditor)")


def check_file(path: str, display: str) -> list[Finding]:
    try:
        with open(path, encoding="utf-8") as f:
            source = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"WARN cannot read {display}: {e}", file=sys.stderr)
        return []
    raw_lines = source.split("\n")
    code_lines = sanitize(source)
    in_test = bool(TEST_PATH.search(path.replace(os.sep, "/")))
    has_main = bool(MAIN_FUN.search("\n".join(code_lines)))
    # `"name" to value` pairs are the API of NamedPreviewParameterProvider and of the hints of PreviewRoot
    has_preview_provider = bool(PREVIEW_PAIR_API.search("\n".join(code_lines)))
    findings: list[Finding] = []
    for idx, code in enumerate(code_lines):
        raw = raw_lines[idx] if idx < len(raw_lines) else ""
        lineno = idx + 1
        for rule, pattern, message in RULES_ON_CODE:
            if rule == "no-unsafe-cast" and IMPORT_ALIAS.match(code):
                continue
            if rule == "no-crashing-collection-api" and in_test:
                continue
            if rule == "android-config-object" and CONFIG_DECL.match(code):
                continue
            if rule == "no-pair-triple" and has_preview_provider:
                continue
            if rule == "no-callback-default" and PROPERTY_DECL.match(code):
                continue
            if rule == "positive-condition" and TOGGLE.search(code) and len(pattern.findall(code)) == 1:
                continue
            if pattern.search(code):
                severity = "check" if rule in CANDIDATE_LINE_RULES else "error"
                if rule == "no-println" and has_main:
                    severity = "check"
                findings.append(Finding(rule, display, lineno, message, raw.strip(), severity))
        if PRECONDITION.search(code):
            findings.append(
                Finding(
                    "no-std-precondition",
                    display,
                    lineno,
                    "Standard check / require / error decide the failure behaviour for you. "
                    "Throw a dedicated exception (or return early). A require defined by the project "
                    "inside a scope (e.g. ActionScope.require) is fine: confirm what this call resolves to.",
                    raw.strip(),
                )
            )
        # Only text in comments and strings: those columns are blanked out in the sanitized line.
        if any(
            m.start() < len(code) and code[m.start()] == " " and m.start() + 1 < len(code) and code[m.start() + 1] == " "
            for m in JA_ASCII_ADJACENT.finditer(raw)
        ):
            findings.append(
                Finding(
                    "ja-ascii-space",
                    display,
                    lineno,
                    "Put a half-width space between Japanese and ASCII letters / digits (e.g. `Kotlin の`, `3 件`).",
                    raw.strip(),
                )
            )
        if NEWLINE_CONCAT.search(raw) and "+" in code:
            findings.append(
                Finding(
                    "no-newline-concat",
                    display,
                    lineno,
                    'Build multi-line text with """...""".trimIndent() or buildString, not "\\n" + concatenation.',
                    raw.strip(),
                )
            )
    findings.extend(block_checks(code_lines, raw_lines, display))
    findings.extend(extension_file_name(code_lines, path, display))
    # A statement-form `?.let` becomes an `if`, so a function-reference hint on that line would contradict it,
    # and the let / run error already covers the candidate on its line.
    default_lines = {f.line for f in findings if f.rule == "no-callback-default"}
    findings = [f for f in findings if not (f.rule == "empty-lambda-reason" and f.line in default_lines)]
    let_lines = {f.line for f in findings if f.rule == "let-null-check"}
    let_run_lines = {f.line for f in findings if f.rule == "let-null-check" and f.severity == "error"}
    findings = [
        f
        for f in findings
        if not (f.rule == "prefer-function-reference" and f.line in let_lines)
        and not (f.rule == "let-null-check" and f.severity == "check" and f.line in let_run_lines)
    ]
    if source and not source.endswith("\n"):
        findings.append(
            Finding(
                "final-newline",
                display,
                len(raw_lines),
                "The file does not end with a newline. End the last line with a line break.",
                raw_lines[-1].strip(),
            )
        )
    total = len(raw_lines) - (1 if raw_lines and raw_lines[-1] == "" else 0)
    if total > FILE_LINES_MAX:
        findings.append(
            Finding("file-too-long", display, 1, f"{total} lines (> {FILE_LINES_MAX}). Split by responsibility.", "")
        )
    elif total > FILE_LINES_WARN:
        findings.append(
            Finding("file-long", display, 1, f"{total} lines (> {FILE_LINES_WARN}). Consider splitting.", "")
        )
    return findings


TOP_LEVEL_DECL = re.compile(
    r"^(?:@\w+(?:\([^)]*\))?\s+)*(?:(?:public|internal|private|inline|suspend|operator|infix|tailrec|const|data|sealed|"
    r"abstract|open|enum|value|annotation|fun|expect|actual)\s+)*(fun|val|var|class|object|interface|typealias)\b(.*)"
)
EXTENSION_DECL = re.compile(r"^\s*(?:<[^>]*>\s*)?[\w.<>?, *]+\.\w+\s*[(:=]|^\s*(?:<[^>]*>\s*)?\([^)]*\)\.\w+")


def extension_file_name(code_lines: list[str], path: str, display: str) -> list[Finding]:
    """Files that only declare extensions are named XxxExt.kt (not XxxExtension(s).kt / XxxUtil(s).kt)."""
    name = os.path.basename(path)
    if not name.endswith(".kt") or name.endswith("Ext.kt"):
        return []
    kinds = []
    for line in code_lines:
        m = TOP_LEVEL_DECL.match(line)
        if m:
            kinds.append(m.group(1) in ("fun", "val", "var") and bool(EXTENSION_DECL.match(m.group(2))))
    if not kinds or not all(kinds):
        return []
    if re.search(r"(Extensions?|Exts)\.kt$", name):
        return [Finding("extension-file-name", display, 1, f"Name extension files `XxxExt.kt`, not `{name}`.", "")]
    if re.search(r"(Utils?|Helpers?)\.kt$", name):
        return [Finding("extension-file-name", display, 1,
                        "This file only declares extensions. Name it `XxxExt.kt`.", "", "check")]
    return []


WHEN_WITH_SUBJECT = re.compile(r"(?<![\w.])when\s*\(")
ELSE_BRANCH = re.compile(r"(?<![\w.])else\s*->")
LAUNCHED_EFFECT = re.compile(r"(?<![\w.])LaunchedEffect\s*\(")
INVOKE_ON_COMPLETION_LAMBDA = re.compile(r"\.invokeOnCompletion\s*\{")
INVOKE_ON_COMPLETION_DECL = re.compile(r"(?<![\w.])fun\s+(?:<[^>]*>\s*)?(?:[\w.<>?]+\.)?invokeOnCompletion\s*\(")
LAMBDA_PARAM = re.compile(r"\s*(\w+)\s*->")
# Calls that are suspend (or start suspending work) and commonly appear in a LaunchedEffect.
KNOWN_SUSPEND = re.compile(
    r"(?<![\w])(delay|withContext|withTimeout\w*|collect\w*|emit|await\w*|send|receive|snapshotFlow|"
    r"first\w*|single\w*|toList|join\w*|animate\w*|scrollTo\w*|animateScrollTo\w*|snapTo|stop|suspendCancellableCoroutine|"
    r"coroutineScope|supervisorScope|yield|show\w*|launch|async)\s*[({]"
)


IF_ON_CLOSED_TYPE = re.compile(
    r"(?<![\w.])if\s*\((?=[^\n]*?(\s!?is\s+[A-Z]|[=!]=\s*[A-Z]\w*\.[A-Z][A-Za-z0-9_]*\b(?!\s*\()))"
)
TAKE_IF_BRANCH = re.compile(r"\.takeUnless\b|\.takeIf\s*\{[^{}]*\}\s*(\?\.(let|also|run|apply)\b|\?:)")
FUN_DECL = re.compile(r"(?<![\w.])fun\s+(?:<[^>]*>\s*)?[\w.<>?, ]*?\w+\s*\(")
USECASE_NOT_FUN_INTERFACE = re.compile(r"(?<![\w])(?<!fun )interface\s+\w*UseCase\b")
USECASE_MOCK_CLASS = re.compile(r"(?<![\w])(?:class|object)\s+(?:\w+\s*)?:\s*\w*UseCase\b")
OR_OPERATOR = re.compile(r"\|\|")
IF_KEYWORD = re.compile(r"(?<![\w.])if\s*\(")
ELSE_BLOCK = re.compile(r"\s*else\s*\{")
MAX_IF_NESTING = 2
_SET_SUBJECT = r"(?<![\w.])([A-Za-z_][\w.]*(?:\(\))?)"
_SET_VALUE = r"(?:\"[^\"\n]*\"|'[^'\n]*'|-?[\w.]+(?:\(\))?)(?![\w.(])"
EQUALS_CHAIN = re.compile(_SET_SUBJECT + r"\s*==\s*" + _SET_VALUE + r"(?:\s*\|\|\s*\1(?![\w.(])\s*==\s*" + _SET_VALUE + r")+")
NOT_EQUALS_CHAIN = re.compile(_SET_SUBJECT + r"\s*!=\s*" + _SET_VALUE + r"(?:\s*&&\s*\1(?![\w.(])\s*!=\s*" + _SET_VALUE + r")+")
PREVIEW_ANNOTATION = re.compile(r"@Preview(?:LightDark|ScreenSizes|FontScale|DynamicColors)?(?!\w)")
PREVIEW_FUN = re.compile(r"(?<![\w.])fun\s+\w+\s*\(")
PREVIEW_PROVIDER_SUPER = re.compile(r"[:,]\s*(?:Collection)?PreviewParameterProvider\s*<")
PREVIEW_ROOT_BODY = re.compile(r"\s*(?::\s*Unit\s*)?=\s*(?:PreviewRoot\s*\{|\w+PreviewTemplate\s*\()")
# `fun dispatch(action: UiAction) { when (action) { ... } }`: a Unit function that only switches on its one parameter
DISPATCH_FUN = re.compile(
    r"(?<![\w.])fun\s+(\w+)\s*\(\s*(\w+)\s*:\s*([A-Z]\w*)\s*,?\s*\)\s*\{\s*when\s*\(\s*(\w+)\s*\)"
)
# `class XxxState(val isLoading: Boolean, val error: Throwable?)`: a flag next to nullables
STATE_CLASS = re.compile(r"(?<![\w.])class\s+(\w+)\s*(?:<[^>]*>\s*)?\(")
STATE_FLAG = re.compile(r"(?<![\w.])va[lr]\s+(is[A-Z]\w*)\s*:\s*Boolean(?![\w?])")
STATE_NULLABLE = re.compile(r"(?<![\w.])va[lr]\s+(\w+)\s*:\s*[^,=\n]*\?(?=\s*(?:=|,|$|\n))")
# `text = "Click me"` / `enabled = true` / `size = ButtonSize.Medium` passed to a composable in a preview
PREVIEW_FIXED_ARG = re.compile(
    r"(?<![\w.])(\w+)\s*=\s*(\"[^\"\n]*\"|true|false|-?\d[\w.]*|[A-Z]\w*\.[A-Z]\w*)\s*(?=[,)\n])"
)
PREVIEW_CALL_NAME = re.compile(r"(\w+)\s*(?:\.\s*\w+\s*)*$")


def _innermost_call(text: str, start: int, pos: int) -> str | None:
    """The name of the call whose argument list holds `pos` (`stringParameter.nullable(` gives stringParameter)."""
    depth = 0
    for i in range(pos - 1, start - 1, -1):
        c = text[i]
        if c == ")":
            depth += 1
        elif c == "(":
            if depth == 0:
                m = re.search(r"([\w.]+)\s*$", text[max(start, i - 80) : i])
                return m.group(1).split(".")[0] if m else None
            depth -= 1
        elif c in "{}" and depth == 0:
            return None
    return None


def _preview_fixed_args(text: str, raw: str, start: int, end: int) -> list[str]:
    """Fixed values passed to composables inside a preview body (not to xxxParameter / event)."""
    found = []
    for m in PREVIEW_FIXED_ARG.finditer(text, start, end):
        call = _innermost_call(text, start, m.start())
        if call is None or call.endswith("Parameter") or call.endswith("Event") or call in ("event", "listOf", "hints"):
            continue
        if not call[:1].isupper():
            continue  # composables are PascalCase; dp(), Color(...) and the like are values
        found.append(f"{m.group(1)} = {raw[m.start(2) : m.end(2)]}")
    return found


THEME_CALL = re.compile(r"(?<![\w.])\w*Theme\s*(?:\([^()]*\)\s*)?\{")
EMPTY_BLOCK = re.compile(r"\{\s*\}")
NOT_A_LAMBDA_BLOCK = re.compile(
    r"(?<![\w.])(fun|class|object|interface|init|constructor|if|else|when|try|catch|finally|while|for|do|get|set)(?!\w)"
)
COMMENT_BODY = re.compile(r"//(.*)|/\*(.*?)\*/", re.S)
NOOP_COMMENT = re.compile(
    r"^\s*(no[- ]?op|noop|nothing|do nothing|does nothing|empty|todo|何もしない|なにもしない|空)\s*[.。]?\s*$",
    re.I,
)
NOT_A_CALL = {"if", "when", "for", "while", "catch", "return", "throw", "in", "is", "as", "val", "var", "else"}


def _match_type_args(text: str, i: int) -> int:
    """Offset of the `>` closing type arguments opened at `<`, or -1 when it does not look like them."""
    depth = 0
    for j in range(i, min(len(text), i + 300)):
        ch = text[j]
        if ch == "<":
            depth += 1
        elif ch == ">" and text[j - 1] != "-":
            depth -= 1
            if depth == 0:
                return j
        elif not (ch.isalnum() or ch in "_ ,.?*()-:@"):
            return -1
    return -1


def one_per_line_groups(text: str) -> list[int]:
    """Offsets of `(` whose argument / parameter list has 2+ entries with two of them on one line."""
    result = []
    # stack entries: [open_offset, is_target, args, shared_line]
    stack: list[list] = []
    depth_other = []  # brackets/braces nested inside a paren group
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "(":
            j = i - 1
            while j >= 0 and text[j] in " \t":
                j -= 1
            k = j
            while k >= 0 and (text[k].isalnum() or text[k] in "_`"):
                k -= 1
            word = text[k + 1 : j + 1]
            is_target = (bool(word) and word not in NOT_A_CALL and not word[0].isdigit()) or (j >= 0 and text[j] == ">")
            stack.append([i, is_target, 1, False, 0])
        elif c == "<" and stack and i > 0 and (text[i - 1].isalnum() or text[i - 1] == "_"):
            # type arguments such as `Pair<String, T>`: their commas do not separate entries
            close = _match_type_args(text, i)
            if close > 0:
                i = close
        elif c in "{[":
            if stack:
                stack[-1][4] += 1
        elif c in "}]":
            if stack and stack[-1][4] > 0:
                stack[-1][4] -= 1
        elif c == "," and stack and stack[-1][4] == 0:
            top = stack[-1]
            m = i + 1
            while m < n and text[m] in " \t":
                m += 1
            if m < n and text[m] not in "\n)":
                top[2] += 1
                top[3] = True
            elif m < n and text[m] == "\n":
                # the next entry starts on its own line; count it if it is not just the closing paren
                q = m
                while q < n and text[q] in " \t\n":
                    q += 1
                if q < n and text[q] != ")":
                    top[2] += 1
        elif c == ")":
            if stack:
                start, is_target, args, shared, _ = stack.pop()
                if is_target and args >= 2 and shared:
                    result.append(start)
        i += 1
    return result


def _match_brace(text: str, open_idx: int) -> int:
    depth = 0
    for j in range(open_idx, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return j
    return -1


def _match_paren(text: str, open_idx: int) -> int:
    depth = 0
    for j in range(open_idx, len(text)):
        if text[j] == "(":
            depth += 1
        elif text[j] == ")":
            depth -= 1
            if depth == 0:
                return j
    return -1


def set_of_chains(text: str) -> list[int]:
    """Offsets of `x == a || x == b` / `x != a && x != b` that read better as `in setOf(...)`.

    Skipped: chains with `null` among the values (use isNullOrEmpty() and the like), and `==`
    chains that sit next to `&&`, where the precedence makes the rewrite change the meaning.
    """
    found = []
    for pattern, operator in ((EQUALS_CHAIN, "=="), (NOT_EQUALS_CHAIN, "!=")):
        for m in pattern.finditer(text):
            values = re.findall(re.escape(operator) + r"\s*(\S+)", m.group(0))
            if any(re.match(r"null(?![\w.])", v) for v in values):
                continue
            if operator == "==":
                before = text[: m.start()].rstrip()
                after = text[m.end():].lstrip()
                if before.endswith("&&") or after.startswith("&&"):
                    continue
            found.append(m.start())
    return sorted(found)


def deep_if_starts(text: str) -> list[int]:
    """Offsets of the `if`s that sit one level deeper than MAX_IF_NESTING.

    Only `{ }` bodies of an `if` / `else` count as a level; `else if` stays on the same level.
    """
    ifs: list[tuple[int, list[tuple[int, int]]]] = []
    for m in IF_KEYWORD.finditer(text):
        close = _match_paren(text, m.end() - 1)
        if close < 0:
            continue
        bodies: list[tuple[int, int]] = []
        pos = close + 1
        while True:
            brace = re.match(r"\s*\{", text[pos:])
            if brace is None:
                break
            open_idx = pos + brace.end() - 1
            end = _match_brace(text, open_idx)
            if end < 0:
                break
            bodies.append((open_idx, end))
            else_block = ELSE_BLOCK.match(text, end + 1)
            if else_block is None:
                break
            pos = else_block.end() - 1
        ifs.append((m.start(), bodies))
    found = []
    for start, _ in ifs:
        depth = 1 + sum(
            1 for other, bodies in ifs if other != start and any(a < start < b for a, b in bodies)
        )
        if depth == MAX_IF_NESTING + 1:
            found.append(start)
    return found


def block_checks(code_lines: list[str], raw_lines: list[str], display: str) -> list[Finding]:
    """Checks that need a whole block: candidates the reviewer confirms."""
    text = "\n".join(code_lines)
    starts = [0]
    for line in code_lines:
        starts.append(starts[-1] + len(line) + 1)

    def line_of(offset: int) -> int:
        lo, hi = 0, len(starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if starts[mid] <= offset:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    def snippet(lineno: int) -> str:
        return raw_lines[lineno - 1].strip() if lineno - 1 < len(raw_lines) else ""

    findings: list[Finding] = []
    for m in DISPATCH_FUN.finditer(text):
        if m.group(2) != m.group(4):
            continue
        lineno = line_of(m.start())
        findings.append(
            Finding(
                "prefer-function-over-sealed-dispatch",
                display,
                lineno,
                f"{m.group(1)}({m.group(2)}: {m.group(3)}) only switches on its parameter. If {m.group(3)} is a sealed type "
                "made to be dispatched here (callers build an element, this when takes it apart), call a function "
                "per element instead (onItemClick(itemId = ...)).",
                snippet(lineno),
                "check",
            )
        )
    for m in STATE_CLASS.finditer(text):
        close = _match_paren(text, m.end() - 1)
        if close < 0:
            continue
        header = text[m.end() : close]
        flags = STATE_FLAG.findall(header)
        nullables = STATE_NULLABLE.findall(header)
        if flags and nullables:
            lineno = line_of(m.start())
            findings.append(
                Finding(
                    "state-as-sealed-interface",
                    display,
                    lineno,
                    f"{m.group(1)} has the Boolean flag {', '.join(flags)} next to the nullable {', '.join(nullables)}. "
                    "If the flag changes what a nullable means (loading / loaded / failed), make it a sealed interface "
                    "with one element per state; independent flags are fine.",
                    snippet(lineno),
                    "check",
                )
            )
    # `||` inside an `x == a || x == b` chain is reported as prefer-in-set-of, not and-only-condition.
    chain_starts = set(set_of_chains(text))
    chain_text = list(text)
    for m in EQUALS_CHAIN.finditer(text):
        if m.start() in chain_starts:
            chain_text[m.start() : m.end()] = [c if c == "\n" else " " for c in m.group(0)]
    or_free_lines = "".join(chain_text).split("\n")
    for m in WHEN_WITH_SUBJECT.finditer(text):
        close = _match_paren(text, m.end() - 1)
        if close < 0:
            continue
        brace = text.find("{", close)
        if brace < 0 or text[close + 1 : brace].strip():
            continue
        end = _match_brace(text, brace)
        if end < 0:
            continue
        body = text[brace + 1 : end]
        # Only else branches at this when's own nesting level.
        depth = 0
        for k, ch in enumerate(body):
            if ch in "{([":
                depth += 1
            elif ch in "})]":
                depth -= 1
            elif depth == 0 and ELSE_BRANCH.match(body, k):
                lineno = line_of(brace + 1 + k)
                findings.append(
                    Finding(
                        "no-else-on-sealed-when",
                        display,
                        lineno,
                        "`else` in a `when` with a subject. If the subject is a sealed type or enum, list "
                        "every case so a new one becomes a compile error.",
                        snippet(lineno),
                        "check",
                    )
                )
                break
    for idx, line in enumerate(code_lines):
        if IF_ON_CLOSED_TYPE.search(line):
            findings.append(
                Finding(
                    "when-for-closed-types",
                    display,
                    idx + 1,
                    "`if` branching on a type check or an entry. If the value is a sealed type or enum, "
                    "use an exhaustive `when` (no else; `null ->` when only null is left).",
                    snippet(idx + 1),
                    "check",
                )
            )
        if USECASE_NOT_FUN_INTERFACE.search(line) or USECASE_MOCK_CLASS.search(line):
            findings.append(
                Finding(
                    "usecase-fun-interface",
                    display,
                    idx + 1,
                    "A UseCase with one method should be a `fun interface`, and its mock a SAM value: "
                    "`val MockXxxUseCase = XxxUseCase { _ -> false }`.",
                    snippet(idx + 1),
                    "check",
                )
            )
        if TAKE_IF_BRANCH.search(line):
            findings.append(
                Finding(
                    "take-if-only-for-null",
                    display,
                    idx + 1,
                    "takeIf / takeUnless used for branching. Use takeIf only as `if (cond) x else null`; "
                    "write other branches with if / else.",
                    snippet(idx + 1),
                    "check",
                )
            )
        if OR_OPERATOR.search(or_free_lines[idx]):
            findings.append(
                Finding(
                    "and-only-condition",
                    display,
                    idx + 1,
                    "`||` in a condition. Rewrite so it reads with && (early returns, a positive helper, "
                    "or a when) unless the || is the clearest form.",
                    snippet(idx + 1),
                    "check",
                )
            )
    for m in FUN_DECL.finditer(text):
        brace = text.find("{", m.end())
        eq = text.find("=", m.end())
        if brace < 0 or (0 <= eq < brace and text[eq + 1 : eq + 2] != "="):
            continue  # expression body, or no body
        # the `{` must close the signature: nothing but a return type / where between `)` and `{`
        end = _match_brace(text, brace)
        if end < 0:
            continue
        body_lines = text.count("\n", brace, end) - 1
        if FUNCTION_BODY_LINES < body_lines:
            lineno = line_of(m.start())
            findings.append(
                Finding(
                    "extract-private-functions",
                    display,
                    lineno,
                    f"Function body is {body_lines} lines (> {FUNCTION_BODY_LINES}). "
                    "Split the steps into private functions named after what they do.",
                    snippet(lineno),
                    "check",
                )
            )
    for chain_start in sorted(chain_starts):
        lineno = line_of(chain_start)
        findings.append(
            Finding(
                "prefer-in-set-of",
                display,
                lineno,
                "The same value is compared with several candidates. Write `x in setOf(a, b)` "
                "(`x !in setOf(a, b)` for `!=` / `&&`), or name the set as a private val.",
                snippet(lineno),
            )
        )
    for if_start in deep_if_starts(text):
        lineno = line_of(if_start)
        findings.append(
            Finding(
                "no-deep-if-nesting",
                display,
                lineno,
                f"`if` nested {MAX_IF_NESTING + 1} levels deep in one function. Leave early (?: return), "
                "join the conditions with &&, or move the inner part into a private function.",
                snippet(lineno),
            )
        )
    for start in one_per_line_groups(text):
        lineno = line_of(start)
        findings.append(
            Finding(
                "one-argument-per-line",
                display,
                lineno,
                "2 or more arguments / parameters: put each on its own line.",
                snippet(lineno),
            )
        )
    for m in LAUNCHED_EFFECT.finditer(text):
        close = _match_paren(text, m.end() - 1)
        if close < 0:
            continue
        brace = text.find("{", close)
        if brace < 0 or text[close + 1 : brace].strip():
            continue
        end = _match_brace(text, brace)
        if end < 0:
            continue
        if not KNOWN_SUSPEND.search(text[brace + 1 : end]):
            lineno = line_of(m.start())
            findings.append(
                Finding(
                    "launched-effect-without-suspend",
                    display,
                    lineno,
                    "No suspend call found in this LaunchedEffect. If nothing in it suspends, use "
                    "SideEffect / DisposableEffect or call it directly. Confirm the calls are not suspend.",
                    snippet(lineno),
                    "check",
                )
            )
    if not INVOKE_ON_COMPLETION_DECL.search(text):
        for m in INVOKE_ON_COMPLETION_LAMBDA.finditer(text):
            brace = m.end() - 1
            end = _match_brace(text, brace)
            if end < 0:
                continue
            body = text[brace + 1 : end]
            param = LAMBDA_PARAM.match(body)
            name = param.group(1) if param else "it"
            if name == "_":
                continue
            n = re.escape(name)
            branches = re.compile(
                rf"(?<![\w.]){n}\s*[!=]=\s*null\b|\bnull\s*[!=]=\s*{n}(?![\w])|(?<![\w.]){n}\s+!?is\s"
                rf"|(?<![\w.])when\s*\(\s*{n}\s*\)"
            )
            if branches.search(body):
                lineno = line_of(m.start())
                findings.append(
                    Finding(
                        "invoke-on-completion-callbacks",
                        display,
                        lineno,
                        "Branching on the cause inside invokeOnCompletion { }. Call the project's extension with "
                        "named arguments: invokeOnCompletion(onSuccess = ..., onCancel = ..., onFailure = ...).",
                        snippet(lineno),
                    )
                )
    for m in PREVIEW_PROVIDER_SUPER.finditer(text):
        decl = max(text.rfind("class ", 0, m.start()), text.rfind("object ", 0, m.start()))
        if decl < 0 or re.search(r"(?<![\w.])abstract\s+$", text[text.rfind("\n", 0, decl) + 1 : decl]):
            continue
        header = text[decl : m.start()]
        # a supertype of this declaration: not a parameter type, not inside a body
        if "{" in header or "}" in header or "=" in header or header.count("(") != header.count(")"):
            continue
        lineno = line_of(decl)
        findings.append(
            Finding(
                "named-preview-parameter-provider",
                display,
                lineno,
                "PreviewParameterProvider implemented directly. Extend NamedPreviewParameterProvider "
                "(\"name\" to value) or NamedCollectionPreviewParameterProvider (any Iterable) so each preview gets a name.",
                snippet(lineno),
                "check",
            )
        )
    for m in LET_ELSE_RUN.finditer(text):
        open_idx = m.end() - 1
        end = _match_brace(text, open_idx) if text[open_idx] == "{" else _match_paren(text, open_idx)
        if end < 0:
            continue
        if re.match(r"\s*\?:\s*run\s*\{", text[end + 1 :]):
            lineno = line_of(m.start())
            findings.append(
                Finding(
                    "let-null-check",
                    display,
                    lineno,
                    "`?.let { } ?: run { }` used as if / else. It is hard to read, and run also runs when let "
                    "returns null. Write if (x != null) { ... } else { ... }.",
                    snippet(lineno),
                )
            )
    for m in PREVIEW_ANNOTATION.finditer(text):
        fn = PREVIEW_FUN.search(text, m.end())
        if fn is None or re.search(r"(?<![\w.])class(?!\w)", text[m.end() : fn.start()]):
            continue
        close = _match_paren(text, fn.end() - 1)
        if close < 0:
            continue
        body = PREVIEW_ROOT_BODY.match(text, close + 1)
        lineno = line_of(fn.start())
        open_brace = text.find("{", close + 1)
        body_end = _match_brace(text, open_brace) if open_brace > 0 else -1
        fixed = _preview_fixed_args(text, "\n".join(raw_lines), open_brace, body_end) if body_end > 0 else []
        if fixed:
            findings.append(
                Finding(
                    "preview-root",
                    display,
                    lineno,
                    "Fixed values are passed in a preview: " + ", ".join(fixed[:6]) + ". Pass each through the "
                    "xxxParameter of its type (stringParameter / booleanParameter / enumParameter ...) so it can be "
                    "changed from the interactive preview; keep it fixed only when nobody needs to change it.",
                    snippet(lineno),
                    "check",
                )
            )
        if body is None:
            findings.append(
                Finding(
                    "preview-root",
                    display,
                    lineno,
                    "Write a preview as `= PreviewRoot { ... }` so preview-only setup (theme, interactive parameters) lives in one place.",
                    snippet(lineno),
                )
            )
            continue
        if text[body.end() - 1] == "(":
            continue  # a generated XxxPreviewTemplate wraps PreviewRoot itself
        end = _match_brace(text, body.end() - 1)
        theme = THEME_CALL.search(text, body.end(), end if end > 0 else len(text))
        if theme is not None:
            theme_line = line_of(theme.start())
            findings.append(
                Finding(
                    "preview-root",
                    display,
                    theme_line,
                    "Do not wrap the content in the app theme again inside PreviewRoot; PreviewRoot applies it.",
                    snippet(theme_line),
                )
            )
    raw_text = "\n".join(raw_lines)
    for m in EMPTY_BLOCK.finditer(text):
        before = text[: m.start()].rstrip()
        if not before:
            continue
        last = before[-1]
        if last in "=(,":
            is_lambda = True
        elif last.isalnum() or last in "_)":
            line_head = before[before.rfind("\n") + 1 :]
            is_lambda = not NOT_A_LAMBDA_BLOCK.search(line_head)
        else:
            is_lambda = False
        if not is_lambda:
            continue
        comments = [
            (a or b or "") for a, b in COMMENT_BODY.findall(raw_text[m.start() + 1 : m.end() - 1])
        ]
        lineno = line_of(m.start())
        if not comments:
            message = "Empty lambda without a comment. Write why it does nothing, e.g. { /* The current spec does nothing on this event */ }."
        elif all(NOOP_COMMENT.match(c) for c in comments):
            message = "The comment in this empty lambda only says it does nothing. Write why it does nothing."
        else:
            continue
        findings.append(Finding("empty-lambda-reason", display, lineno, message, snippet(lineno)))
    return findings


# What a rule is about, in the order the rule list shows them. `tags` decide which rules are read;
# `category` only groups them for people. Keep in sync with the rule tables in skills/kotlin-style(.ja).md.
CATEGORIES = {
    "naming": "命名",
    "types": "null と型",
    "control-flow": "条件と分岐",
    "errors": "例外とエラー",
    "functions": "関数と API の形",
    "comments": "コメントと KDoc",
    "format": "書式とファイル",
    "project": "プロジェクトと保守",
    "compose": "Compose の UI",
    "test": "テスト",
}


def load_rules() -> list[dict]:
    """Read the frontmatter of every references/rules/*.md."""
    rules = []
    for name in sorted(os.listdir(RULES_DIR)):
        if not name.endswith(".md"):
            continue
        path = os.path.normpath(os.path.join(RULES_DIR, name))
        with open(path, encoding="utf-8") as f:
            text = f.read()
        m = re.match(r"---\n(.*?)\n---\n", text, re.S)
        if not m:
            raise ValueError(f"{path}: missing frontmatter")
        meta: dict = {"path": path}
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            value = value.strip()
            if value.startswith("[") and value.endswith("]"):
                meta[key.strip()] = [v.strip() for v in value[1:-1].split(",") if v.strip()]
            else:
                meta[key.strip()] = value
        meta.setdefault("aliases", [])
        if meta.get("category") not in CATEGORIES:
            raise ValueError(
                f"{path}: frontmatter `category` must be one of {', '.join(CATEGORIES)} "
                f"(got {meta.get('category')!r}). Add `category: <one of them>` under `tags`."
            )
        rules.append(meta)
    return rules


TEST_PATH = re.compile(r"(^|/)(test|tests|testFixtures|integrationTest|[A-Za-z]+Test)/")


def detect_tags(paths: list[str], force_library: bool) -> list[str]:
    tags = {"general"}
    if force_library:
        tags.add("library")
    checked_dirs: dict[str, bool] = {}
    for path in paths:
        norm = path.replace(os.sep, "/")
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        if "androidx.compose" in text or "@Composable" in text:
            tags.add("compose")
        if TEST_PATH.search(norm) or "io.kotest" in text or "org.junit" in text:
            tags.add("test")
        if "library" not in tags and _has_explicit_api(os.path.dirname(os.path.abspath(path)), checked_dirs):
            tags.add("library")
    order = ["general", "compose", "test", "library"]
    return [t for t in order if t in tags]


def _has_explicit_api(directory: str, cache: dict[str, bool]) -> bool:
    """True when the nearest build file above `directory` (or the root build file) enables explicitApi()."""
    visited = []
    found = False
    d = directory
    while True:
        if d in cache:
            found = cache[d]
            break
        visited.append(d)
        for build in ("build.gradle.kts", "build.gradle"):
            p = os.path.join(d, build)
            if os.path.isfile(p):
                try:
                    with open(p, encoding="utf-8") as f:
                        if "explicitApi" in f.read():
                            found = True
                except OSError:
                    pass
        if found or os.path.isdir(os.path.join(d, ".git")) or os.path.isfile(os.path.join(d, "settings.gradle.kts")):
            break
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    for v in visited:
        cache[v] = found
    return found


WARNINGS_AS_ERRORS = re.compile(r"allWarningsAsErrors\s*(?:=\s*true|\.set\(\s*true\s*\))")


def _gradle_root(directory: str) -> str | None:
    """The outermost Gradle project up to the git root (included builds count as part of it)."""
    root = None
    d = directory
    while True:
        if any(os.path.isfile(os.path.join(d, s)) for s in ("settings.gradle.kts", "settings.gradle", "build.gradle.kts")):
            root = d
        if os.path.isdir(os.path.join(d, ".git")):
            return root
        parent = os.path.dirname(d)
        if parent == d:
            return root
        d = parent


def _is_build_logic(path: str) -> bool:
    lowered = path.replace(os.sep, "/").lower()
    return any(k in lowered for k in ("/build-logic", "/buildlogic", "/buildsrc", "/convention"))


def warnings_as_errors_findings(paths: list[str]) -> list[Finding]:
    """One finding per Gradle project whose build never sets allWarningsAsErrors = true."""
    roots = {r for r in (_gradle_root(os.path.dirname(os.path.abspath(p))) for p in paths) if r}
    findings: list[Finding] = []
    for root in sorted(roots):
        found = False
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and (d != "src" or _is_build_logic(dirpath))]
            for name in filenames:
                if not (name.endswith(".gradle.kts") or name.endswith(".gradle")
                        or (name.endswith((".kt", ".kts")) and _is_build_logic(dirpath))):
                    continue
                try:
                    with open(os.path.join(dirpath, name), encoding="utf-8") as f:
                        if WARNINGS_AS_ERRORS.search(f.read()):
                            found = True
                            break
                except (OSError, UnicodeDecodeError):
                    pass
            if found:
                break
        if not found:
            build = next(
                (os.path.join(root, b) for b in ("build.gradle.kts", "build.gradle", "settings.gradle.kts") if os.path.isfile(os.path.join(root, b))),
                root,
            )
            findings.append(
                Finding(
                    "all-warnings-as-errors",
                    build,
                    1,
                    "No build file sets kotlin { compilerOptions { allWarningsAsErrors = true } }. "
                    "Set it (in a convention plugin or every Kotlin module) so warnings cannot pile up.",
                    "",
                )
            )
    return findings


def setup_notices(paths: list[str]) -> list[str]:
    """`SETUP ...` lines for the projects of `paths` whose setup report is due (see setup_report.py notice)."""
    # Imported here: setup_report imports this module
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # also under python3 -I
    import setup_report

    lines = []
    roots = {r for r in (_gradle_root(os.path.dirname(os.path.abspath(p))) for p in paths) if r}
    for root in sorted(roots):
        try:
            line = setup_report.notice_line(root)
        except Exception as e:  # noqa: BLE001 - a broken notice must not take the review down with it
            print(f"WARN setup notice skipped for {root}: {e}", file=sys.stderr)
            continue
        if line:
            lines.append(f"{line} project={root}")
    return lines


def rules_to_read(rules: list[dict], tags: list[str], findings: list[Finding]) -> list[str]:
    fired = {f.rule for f in findings}
    read = []
    for r in rules:
        ids = {r["id"], *r["aliases"]}
        if r["detect"] == "review" and set(r["tags"]) & set(tags):
            read.append(r["path"])
        elif r["detect"] == "candidate" and ids & fired:
            read.append(r["path"])
    return read


def iter_kotlin_files(paths: list[str]):
    for p in paths:
        if os.path.isfile(p):
            if p.endswith(KOTLIN_SUFFIXES):
                yield p
            continue
        if not os.path.isdir(p):
            raise FileNotFoundError(p)
        for root, dirs, files in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if name.endswith(KOTLIN_SUFFIXES):
                    yield os.path.join(root, name)


def added_lines(base: str, repo: str) -> dict[str, set[int]]:
    cmd = ["git", "-C", repo, "diff", "--no-color", "-U0", base, "--", "*.kt", "*.kts"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip())
    result: dict[str, set[int]] = {}
    current = None
    for line in proc.stdout.splitlines():
        if line.startswith("+++ "):
            target = line[4:]
            current = None if target == "/dev/null" else target[2:] if target.startswith("b/") else target
            if current:
                result.setdefault(current, set())
        elif line.startswith("@@") and current:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            if m:
                start, count = int(m.group(1)), int(m.group(2) or "1")
                result[current].update(range(start, start + count))
    return result


KOTLIN_KEYWORDS = {
    "fun", "val", "var", "class", "object", "interface", "return", "if", "else", "when", "for", "while", "do",
    "try", "catch", "finally", "throw", "true", "false", "null", "this", "super", "is", "in", "as", "import",
    "package", "private", "internal", "public", "protected", "override", "suspend", "data", "sealed", "enum",
    "const", "inline", "operator", "it", "Unit", "String", "Int", "Long", "Boolean", "Float", "Double", "Any",
    "List", "Map", "Set", "listOf", "mapOf", "setOf", "let", "also", "apply", "run", "with", "map", "filter",
}
IDENT = re.compile(r"(?<![\w$])([A-Za-z_]\w{2,})")


def removed_identifiers(base: str, repo: str) -> set[str]:
    """Names used on lines the diff removed or changed, minus names whose declaration was removed."""
    cmd = ["git", "-C", repo, "diff", "--no-color", "-U0", base, "--", "*.kt", "*.kts"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip())
    removed = [line[1:] for line in proc.stdout.splitlines() if line.startswith("-") and not line.startswith("---")]
    names: set[str] = set()
    for line in removed:
        code = "".join(sanitize(line + "\n")).strip()
        if IMPORT_ALIAS.match(code) or code.startswith("package "):
            continue
        names.update(n for n in IDENT.findall(code) if n not in KOTLIN_KEYWORDS)
    return names


def unused_after_change(base: str, repo: str) -> list[Finding]:
    """Declarations in the repo that nothing references any more after the diff removed a use."""
    findings: list[Finding] = []
    for name in sorted(removed_identifiers(base, repo))[:500]:
        proc = subprocess.run(
            ["git", "-C", repo, "grep", "-n", "-w", "--full-name", name, "--", "*.kt", "*.kts"],
            capture_output=True, text=True,
        )
        hits = [h for h in proc.stdout.splitlines() if h.count(":") >= 2]
        decl = re.compile(
            rf"(?<![\w.])(fun|val|var|class|object|interface|typealias)\s+(?:<[^>]*>\s*)?(?:[\w.<>?]+\.)?{re.escape(name)}\b"
        )
        declarations, uses = [], 0
        for h in hits:
            path, lineno, text = h.split(":", 2)
            code = "".join(sanitize(text + "\n"))
            if not re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", code) or IMPORT_ALIAS.match(code):
                continue
            if decl.search(code):
                declarations.append((path, int(lineno), text.strip()))
            else:
                uses += 1
        if uses == 0:
            for path, lineno, text in declarations:
                findings.append(
                    Finding(
                        "unused-after-change",
                        path,
                        lineno,
                        f"`{name}` was used on a line this change removed or changed, and nothing references it "
                        "now. Delete it if it is unused (check overrides, public API, reflection and DI first).",
                        text,
                        "check",
                    )
                )
    return findings


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--diff", metavar="BASE", help="only report lines added since BASE")
    parser.add_argument("--repo", default=".", help="git repository for --diff (default: .)")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--library", action="store_true", help="treat the target as library code")
    parser.add_argument("--show-rules", action="store_true",
                        help="after the findings, print the body of every rule in `read` (text mode)")
    parser.add_argument("--list-rules", action="store_true", help="print every rule and exit")
    args = parser.parse_args(argv)

    rules = load_rules()
    if args.list_rules:
        order = list(CATEGORIES)
        for r in sorted(rules, key=lambda r: (order.index(r["category"]), r["id"])):
            print(f"{r['id']}\t{r['category']}\t[{', '.join(r['tags'])}]\t{r['detect']}\t{r['summary']}")
        return 0

    if bool(args.paths) == bool(args.diff):
        print(
            "ERROR give either PATH... or --diff BASE (not both, not neither).\n"
            "  e.g. check_style.py src/   or   check_style.py --diff origin/main",
            file=sys.stderr,
        )
        return 2

    findings: list[Finding] = []
    files = 0
    checked: list[str] = []
    if args.diff:
        try:
            changed = added_lines(args.diff, args.repo)
        except RuntimeError as e:
            print(
                f"ERROR git diff against '{args.diff}' failed: {e}\n"
                "  Check that --repo points at a git repository and BASE exists (git fetch it first).",
                file=sys.stderr,
            )
            return 2
        root = subprocess.run(
            ["git", "-C", args.repo, "rev-parse", "--show-toplevel"], capture_output=True, text=True
        ).stdout.strip()
        for rel, lines in sorted(changed.items()):
            full = os.path.join(root, rel)
            if not os.path.isfile(full):
                continue
            files += 1
            checked.append(full)
            for f in check_file(full, rel):
                if f.rule.startswith("file-") or f.rule == "final-newline" or f.line in lines:
                    findings.append(f)
        findings.extend(unused_after_change(args.diff, args.repo))
    else:
        try:
            for path in iter_kotlin_files(args.paths):
                files += 1
                checked.append(path)
                findings.extend(check_file(path, path))
        except FileNotFoundError as e:
            print(f"ERROR path not found: {e}. Pass existing files or directories.", file=sys.stderr)
            return 2

    findings.extend(warnings_as_errors_findings(checked))
    tags = detect_tags(checked, args.library)
    read = rules_to_read(rules, tags, findings)
    if args.json:
        print(json.dumps(
            {"files": files, "tags": tags, "read": read, "findings": [asdict(f) for f in findings]},
            ensure_ascii=False, indent=2,
        ))
    else:
        for f in findings:
            print(f"{f.path}:{f.line}: {f.severity} [{f.rule}] {f.message}" + (f"\n    {f.snippet}" if f.snippet else ""))
        for path in read:
            if args.show_rules:
                with open(path, encoding="utf-8") as f:
                    body = re.sub(r"^---\n.*?\n---\n\n?", "", f.read(), count=1, flags=re.S)
                print(f"\n<!-- {os.path.relpath(path, os.path.join(RULES_DIR, '..', '..'))} -->\n{body.rstrip()}")
            else:
                print(f"READ {path}")
        for line in setup_notices(checked):
            print(line)
        print(f"OK kotlin-style-check: files={files} findings={len(findings)} tags={','.join(tags)} read={len(read)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
