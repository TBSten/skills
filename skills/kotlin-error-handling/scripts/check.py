#!/usr/bin/env python3
"""Finds error-handling convention violations in Kotlin code (kotlin-error-handling skill).

Rules:
  suspend-run-catching   runCatching in a suspend context (swallows CancellationException; use runSuspendCatching)
  swallow-cancellation   catch (Exception|Throwable) in a suspend context with no CancellationException catch before it
                         and no rethrow in its body
  empty-catch            a catch block with nothing in it (not even a comment saying why)

Severity: "error" when the suspend context comes from the enclosing suspend fun / coroutine builder itself,
"check" when it was inherited through a lambda (the lambda may not run in a coroutine; confirm by reading).
A line with `kotlin-error-handling:ignore` in a comment is skipped.

Usage:
  check.py <path...>                     files or directories (*.kt)
  check.py --diff <BASE> [--repo DIR]    only *.kt files changed since BASE, and only findings on changed lines

Output: one finding per line "path:line severity rule message", then
"OK|NG kotlin-error-handling-check: files=N findings=M errors=E checks=C".
Exit 0 when there is no "error" finding ("check" findings alone still exit 0) / 1 when there is one / 2 on usage errors.
Standard library only. Run it as-is; do not edit or reimplement it.
"""
import argparse
import os
import re
import subprocess
import sys

COROUTINE_BUILDERS = (
    "launch|async|runBlocking|runTest|coroutineScope|supervisorScope|withContext|withTimeout|withTimeoutOrNull|"
    "flow|channelFlow|callbackFlow|produce|LaunchedEffect|produceState|repeatOnLifecycle|invokeSuspend|suspend"
)
BUILDER_RE = re.compile(r"\b(" + COROUTINE_BUILDERS + r")\s*(\([^{}]*\))?\s*$")
# blocks that are not lambdas: they keep the context (and its "own") of the enclosing block
CONTROL_RE = re.compile(r"(\b(try|else|do|finally)|\b(if|when|for|while|catch)\s*\(.*\)|\bwhen|->)$", re.S)
KEYWORD_RE = re.compile(r"\b(suspend\s+fun|fun|class|object|interface)\b")
CATCH_RE = re.compile(r"\bcatch\s*\(\s*\w+\s*:\s*([\w.]+)\s*\)\s*\{")
CANCEL_TYPES = re.compile(r"(^|\.)(CancellationException|TimeoutCancellationException)$")
BROAD_TYPES = {"Exception", "Throwable", "kotlin.Exception", "kotlin.Throwable", "java.lang.Exception"}
IGNORE = "kotlin-error-handling:ignore"


def strip(text):
    """Blanks out comments and string literals, keeping offsets and newlines."""
    out = list(text)
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                if out[k] != "\n":
                    out[k] = " "
            i = j
        elif text.startswith('"""', i):
            j = text.find('"""', i + 3)
            j = n if j < 0 else j + 3
            for k in range(i + 3, j - 3):
                if out[k] != "\n":
                    out[k] = " "
            i = j
        elif c == '"' or c == "'":
            j = i + 1
            while j < n and text[j] != c and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            for k in range(i + 1, min(j, n)):
                out[k] = " "
            i = j + 1
        else:
            i += 1
    return "".join(out)


def analyze(path, text, rel):
    code = strip(text)
    lines = text.split("\n")
    line_starts = [0]
    for m in re.finditer("\n", text):
        line_starts.append(m.end())

    def line_of(offset):
        lo, hi = 0, len(line_starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if line_starts[mid] <= offset:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    # brace frames: for every "{" decide whether it opens a suspend context
    match = {}
    ctx_at = {}  # offset of "{" -> (is_suspend, own)
    stack = []  # (offset, is_suspend, own)
    boundary = 0
    for i, c in enumerate(code):
        if c == "{":
            header = code[boundary:i]
            parent = stack[-1][1] if stack else False
            parent_own = stack[-1][2] if stack else True
            last = None
            for k in KEYWORD_RE.finditer(header):
                last = k
            if BUILDER_RE.search(header.rstrip()):
                frame = (True, True)
            elif last is not None:
                frame = (last.group(1).startswith("suspend"), True)
            elif CONTROL_RE.search(header.rstrip()):
                frame = (parent, parent_own)
            else:
                frame = (parent, False)
            stack.append((i, frame[0], frame[1]))
            ctx_at[i] = frame
            boundary = i + 1
        elif c == "}":
            if stack:
                start = stack.pop()[0]
                match[start] = i
                match[i] = start
            boundary = i + 1
        elif c == ";":
            boundary = i + 1

    def context(offset):
        """(is_suspend, own) of the innermost frame containing offset."""
        best = None
        for start, end in ((s, e) for s, e in match.items() if s < e):
            if start < offset < end and (best is None or start > best):
                best = start
        return ctx_at.get(best, (False, True)) if best is not None else (False, True)

    findings = []

    def add(offset, severity, rule, message):
        ln = line_of(offset)
        if IGNORE in lines[ln - 1]:
            return
        findings.append((ln, severity, rule, message))

    for m in re.finditer(r"\brunCatching\b", code):
        if code[max(0, m.start() - 7):m.start()].endswith("Suspend"):
            continue
        start = max(code.rfind(ch, 0, m.start()) for ch in "{};") + 1
        keywords = list(KEYWORD_RE.finditer(code[start:m.start()]))
        is_suspend, own = context(m.start())
        if keywords:  # expression body: "suspend fun x() = runCatching { ... }"
            is_suspend, own = keywords[-1].group(1).startswith("suspend"), True
        if is_suspend:
            add(m.start(), "error" if own else "check", "suspend-run-catching",
                "suspend の文脈で runCatching を使っている (CancellationException も捕まえる)。runSuspendCatching にする")

    for m in CATCH_RE.finditer(code):
        body_start = m.end() - 1
        body_end = match.get(body_start)
        if body_end is None:
            continue
        body_text = text[body_start + 1:body_end]
        if not body_text.strip():
            add(m.start(), "error", "empty-catch",
                "空の catch で例外を捨てている。HandleError / HandleWarning に流すか、捨てて良い理由をコメントで書く")
        ctype = m.group(1)
        if ctype not in BROAD_TYPES:
            continue
        if re.search(r"\bthrow\b", code[body_start:body_end]):
            continue
        # walk back over the sibling catch blocks to the try; the try block decides the context
        types = []
        try_ctx = None
        pos = m.start()
        while True:
            j = pos - 1
            while j >= 0 and code[j].isspace():
                j -= 1
            if j < 0 or code[j] != "}" or j not in match:
                break
            open_brace = match[j]
            head = code[:open_brace].rstrip()
            prev = re.search(r"\bcatch\s*\(\s*\w+\s*:\s*([\w.]+)\s*\)$", head)
            if prev:
                types.append(prev.group(1))
                pos = prev.start()
                continue
            if re.search(r"\btry$", head):
                try_ctx = ctx_at.get(open_brace)
            break
        is_suspend, own = try_ctx if try_ctx is not None else context(m.start())
        if not is_suspend:
            continue
        if any(CANCEL_TYPES.search(t) for t in types):
            continue
        add(m.start(), "error" if own else "check", "swallow-cancellation",
            "suspend の文脈で %s を catch していて CancellationException を再スローしていない。"
            "手前に catch (e: CancellationException) { throw e } を置くか runSuspendCatching にする" % ctype)
    return [(rel, *f) for f in sorted(findings)]


def display(path):
    rel = os.path.relpath(path)
    return os.path.abspath(path) if rel.startswith("..") else rel


def changed(base, repo):
    def git(*args):
        r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
        if r.returncode != 0:
            print("ERROR check: git %s が失敗した: %s" % (" ".join(args), r.stderr.strip()), file=sys.stderr)
            print("FIX: BASE を git fetch してから再実行する。git リポジトリでなければファイルのパスを渡す", file=sys.stderr)
            sys.exit(2)
        return r.stdout
    root = git("rev-parse", "--show-toplevel").strip()
    files = {}
    current = None
    for line in git("diff", "-U0", base, "--", "*.kt").split("\n"):
        if line.startswith("+++ "):
            current = None if line.endswith("/dev/null") else line[6:]
            if current:
                files[current] = set()
        elif line.startswith("@@") and current:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            start, count = int(m.group(1)), int(m.group(2) or "1")
            files[current].update(range(start, start + count))
    for line in git("ls-files", "--others", "--exclude-standard", "--", "*.kt").split("\n"):
        if line:
            files[line] = None  # untracked: every line counts
    return root, files


def main():
    p = argparse.ArgumentParser(description="Check Kotlin error-handling conventions.")
    p.add_argument("paths", nargs="*")
    p.add_argument("--diff", metavar="BASE")
    p.add_argument("--repo", default=".")
    a = p.parse_args()
    if not a.paths and not a.diff:
        print("ERROR check: 対象が無い", file=sys.stderr)
        print("FIX: ファイル・ディレクトリを渡すか --diff <BASE> を付ける", file=sys.stderr)
        sys.exit(2)

    targets = []  # (abs path, rel, lines or None)
    if a.diff:
        root, files = changed(a.diff, a.repo)
        for rel, lines in sorted(files.items()):
            path = os.path.join(root, rel)
            if os.path.isfile(path):
                targets.append((path, rel, lines))
    for path in a.paths:
        if os.path.isdir(path):
            for r, dirs, fs in os.walk(path):
                dirs[:] = [d for d in dirs if d not in {".git", "build", ".gradle", ".kotlin", ".claude", "node_modules"}]
                for f in sorted(fs):
                    if f.endswith(".kt"):
                        full = os.path.join(r, f)
                        targets.append((full, display(full), None))
        elif os.path.isfile(path):
            targets.append((path, display(path), None))
        else:
            print("ERROR check: パスが無い: " + path, file=sys.stderr)
            print("FIX: 存在するファイル・ディレクトリを渡す", file=sys.stderr)
            sys.exit(2)

    total = []
    for path, rel, lines in targets:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for finding in analyze(path, text, rel):
            if lines is None or finding[1] in lines:
                total.append(finding)
    for rel, ln, severity, rule, message in total:
        print("%s:%d %s %s %s" % (rel, ln, severity, rule, message))
    errors = sum(1 for f in total if f[2] == "error")
    print("%s kotlin-error-handling-check: files=%d findings=%d errors=%d checks=%d"
          % ("NG" if errors else "OK", len(targets), len(total), errors, len(total) - errors))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
