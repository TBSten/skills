#!/usr/bin/env python3
"""Mechanical checks for the kotlin-style skill.

Finds the style violations that a regex can decide on its own (`!!`, `as`, standard
preconditions, `"\\n" +` concatenation, star imports, SCREAMING_SNAKE_CASE `const val`, missing final newline, file length), plus candidates
marked severity "check" that the reviewer confirms (`else` in a `when` with a subject,
a LaunchedEffect with no known suspend call). Everything that needs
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
--list-rules prints every rule (id, tags, detect, summary) and exits.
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
        "no-star-import",
        re.compile(r"^\s*import\s+[\w.`]+\.\*\s*$"),
        "Star imports are not allowed. Import each name.",
    ),
]

PRECONDITION = re.compile(r"(?<![\w.])(?<!fun )(check|require|checkNotNull|requireNotNull|error)\s*[({]")
NEWLINE_CONCAT = re.compile(r'\\n"\s*\+|\+\s*"[^"\n]*\\n[^"\n]*"\s*\+')
IMPORT_ALIAS = re.compile(r"^\s*import\s")


def check_file(path: str, display: str) -> list[Finding]:
    try:
        with open(path, encoding="utf-8") as f:
            source = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"WARN cannot read {display}: {e}", file=sys.stderr)
        return []
    raw_lines = source.split("\n")
    code_lines = sanitize(source)
    findings: list[Finding] = []
    for idx, code in enumerate(code_lines):
        raw = raw_lines[idx] if idx < len(raw_lines) else ""
        lineno = idx + 1
        for rule, pattern, message in RULES_ON_CODE:
            if rule == "no-unsafe-cast" and IMPORT_ALIAS.match(code):
                continue
            if pattern.search(code):
                findings.append(Finding(rule, display, lineno, message, raw.strip()))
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


WHEN_WITH_SUBJECT = re.compile(r"(?<![\w.])when\s*\(")
ELSE_BRANCH = re.compile(r"(?<![\w.])else\s*->")
LAUNCHED_EFFECT = re.compile(r"(?<![\w.])LaunchedEffect\s*\(")
# Calls that are suspend (or start suspending work) and commonly appear in a LaunchedEffect.
KNOWN_SUSPEND = re.compile(
    r"(?<![\w])(delay|withContext|withTimeout\w*|collect\w*|emit|await\w*|send|receive|snapshotFlow|"
    r"first\w*|single\w*|toList|join\w*|animate\w*|scrollTo\w*|animateScrollTo\w*|snapTo|stop|suspendCancellableCoroutine|"
    r"coroutineScope|supervisorScope|yield|show\w*|launch|async)\s*[({]"
)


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
    return findings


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
        for r in rules:
            print(f"{r['id']}\t[{', '.join(r['tags'])}]\t{r['detect']}\t{r['summary']}")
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
    else:
        try:
            for path in iter_kotlin_files(args.paths):
                files += 1
                checked.append(path)
                findings.extend(check_file(path, path))
        except FileNotFoundError as e:
            print(f"ERROR path not found: {e}. Pass existing files or directories.", file=sys.stderr)
            return 2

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
        print(f"OK kotlin-style-check: files={files} findings={len(findings)} tags={','.join(tags)} read={len(read)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
