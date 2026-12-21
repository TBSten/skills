"""Small Kotlin source reader shared by the kotlin-domain-model scripts (standard library only).

It does not parse Kotlin fully. It reads what the scripts need from ordinary model code:
top-level type declarations, their primary constructor parameters, package and imports.
"""
import os
import re

SKIP_DIRS = {".git", ".gradle", "build", ".idea", ".kotlin", "node_modules", ".claude"}
DECL_RE = re.compile(
    r"^((?:(?:public|internal|private|protected|data|value|enum|sealed|abstract|open|annotation|fun|inline)\s+)*)"
    r"(class|interface|object)\s+([A-Za-z_]\w*)",
    re.M,
)
PACKAGE_RE = re.compile(r"^package\s+([\w.]+)", re.M)
IMPORT_RE = re.compile(r"^import\s+([\w.]+)(?:\s+as\s+\w+)?\s*$", re.M)


def walk_kt(root, include_tests=True):
    """Yields the .kt files under root, skipping build output and tool directories."""
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        if not include_tests and is_test_path(current):
            continue
        for name in sorted(files):
            if name.endswith(".kt"):
                yield os.path.join(current, name)


def is_test_path(path):
    parts = re.split(r"[\\/]", path)
    for part in parts:
        if part in ("test", "androidTest", "commonTest", "jvmTest", "iosTest", "androidUnitTest",
                    "androidInstrumentedTest", "jsTest", "wasmJsTest", "nativeTest", "desktopTest"):
            return True
    return False


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def strip_comments(text):
    """Blanks out comments and string contents, keeping line numbers and offsets."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
        elif text.startswith('"""', i):
            j = text.find('"""', i + 3)
            j = n if j < 0 else j + 3
            out.append('"' + re.sub(r"[^\n]", " ", text[i + 1:j - 1]) + '"')
            i = j
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"' and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            j = min(j + 1, n)
            out.append('"' + " " * max(0, j - i - 2) + ('"' if j - i >= 2 else ""))
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def package_of(text):
    m = PACKAGE_RE.search(text)
    return m.group(1) if m else ""


def imports_of(text):
    return IMPORT_RE.findall(text)


def split_top(s, sep=","):
    """Splits s on sep outside of (), <>, [] and {}."""
    parts = []
    depth = 0
    cur = []
    for c in s:
        if c in "(<[{":
            depth += 1
        elif c in ")>]}":
            depth -= 1
        if c == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
    if "".join(cur).strip():
        parts.append("".join(cur))
    return parts


def balanced(text, start, open_c="(", close_c=")"):
    """Returns the index just after the bracket that closes the one at text[start]."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == open_c:
            depth += 1
        elif text[i] == close_c:
            depth -= 1
            if depth == 0:
                return i + 1
    return len(text)


def top_level_types(text):
    """Top-level (column 0) type declarations: [{name, kind, modifiers, params, line, enum_entries}]."""
    clean = strip_comments(text)
    result = []
    for m in DECL_RE.finditer(clean):
        modifiers = m.group(1).split()
        keyword = m.group(2)
        name = m.group(3)
        if "private" in modifiers:
            continue
        if keyword == "interface" and "fun" in modifiers:
            kind = "fun interface"
        elif keyword == "interface":
            kind = "sealed interface" if "sealed" in modifiers else "interface"
        elif keyword == "object":
            kind = "data object" if "data" in modifiers else "object"
        else:
            kind = next((k + " class" for k in ("data", "value", "enum", "sealed", "annotation", "abstract") if k in modifiers), "class")
        pos = m.end()
        if pos < len(clean) and clean[pos] == "<":
            pos = balanced(clean, pos, "<", ">")
        rest = clean[pos:]
        params = []
        cm = re.match(r"\s*(?:(?:private|internal|public|protected)\s+)?(?:constructor\s*)?\(", rest)
        if cm and keyword == "class":
            open_at = pos + cm.end() - 1
            close_at = balanced(clean, open_at)
            raw = text[open_at + 1:close_at - 1]
            params = parse_params(raw)
            pos = close_at
        entries = []
        if kind == "enum class":
            body_at = clean.find("{", pos)
            if body_at >= 0:
                body = clean[body_at + 1:balanced(clean, body_at, "{", "}") - 1]
                head = body.split(";")[0]
                for part in split_top(head):
                    em = re.match(r"\s*(?:@\w+(?:\([^)]*\))?\s*)*([A-Za-z_]\w*)", part)
                    if em:
                        entries.append(em.group(1))
        result.append({
            "name": name,
            "kind": kind,
            "params": params,
            "line": clean.count("\n", 0, m.start()) + 1,
            "enum_entries": entries,
        })
    return result


def parse_params(raw):
    params = []
    for part in split_top(strip_comments(raw)):
        part = part.strip()
        if not part:
            continue
        part = re.sub(r"^(?:@[\w.]+(?:\([^)]*\))?\s*)+", "", part)
        m = re.match(r"(?:(?:private|internal|public|protected|override|open)\s+)*(?:val|var)?\s*([A-Za-z_]\w*)\s*:\s*(.+?)\s*(=.*)?$", part, re.S)
        if not m:
            continue
        params.append({
            "name": m.group(1),
            "type": re.sub(r"\s+", " ", m.group(2)).strip(),
            "has_default": m.group(3) is not None,
        })
    return params


def references(text, name):
    """True when the code (comments and strings removed) uses the simple name."""
    return re.search(r"(?<![\w.])%s\b" % re.escape(name), strip_comments(text)) is not None
