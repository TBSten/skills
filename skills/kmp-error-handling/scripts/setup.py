#!/usr/bin/env python3
"""Places the kmp-error-handling base code and the path-triggered rule into a Kotlin project.

What it does (idempotent):
  1. Preflight: looks for existing AppError / HandleError / HandleWarning / runSuspendCatching definitions
     outside the destinations (exit 3 when found)
  2. Copies assets/kotlin/*.kt to <dir>/<package path>/ of the layer each file belongs to, replaces the package,
     drops the "配置先 / TODO: package" header and adds imports between layers that use different packages
  3. Writes <project>/.claude/rules/kmp-error-handling.md: paths frontmatter + references/conventions.md
     + a table of where each file was placed

Layers and files:
  domain : AppError.kt HandleError.kt HandleWarning.kt RunSuspendCatching.kt SuspendFunctionChain.kt
  data   : ToAppError.kt
  ui     : HandleErrorDefault.kt
  app    : ErrorHandlingProviders.kt
  test   : HandleErrorForTest.kt
A layer that is not given falls back to domain (so a single-module project only needs --layer domain=...).

The last line of stdout is a single-line JSON result. Exit codes:
  0 ok / 1 invalid arguments (see FIX: on stderr) /
  2 a destination file already exists with different content (rerun with --force after confirming) /
  3 ACTION_REQUIRED (the base types are already defined elsewhere; see "existing" in the JSON)

Standard library only. Run it as-is; do not edit or reimplement it.
"""
import argparse
import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.normpath(os.path.join(SCRIPT_DIR, ".."))
ASSET_DIR = os.path.join(SKILL_DIR, "assets", "kotlin")
CONVENTIONS = os.path.join(SKILL_DIR, "references", "conventions.md")
RULE_REL = os.path.join(".claude", "rules", "kmp-error-handling.md")
LAYERS = ["domain", "data", "ui", "app", "test"]
PACKAGE_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)*$")

# file id -> (layer, symbols it uses from other files: {file id: [symbol, ...]})
FILES = {
    "AppError": ("domain", {}),
    "HandleError": ("domain", {"RunSuspendCatching": ["runSuspendCatching"]}),
    "HandleWarning": ("domain", {}),
    "RunSuspendCatching": ("domain", {}),
    "SuspendFunctionChain": ("domain", {}),
    "ToAppError": ("data", {"AppError": ["AppError"]}),
    "HandleErrorDefault": ("ui", {"HandleError": ["HandleError"]}),
    "ErrorHandlingProviders": ("app", {
        "HandleError": ["HandleError"],
        "HandleWarning": ["HandleWarning"],
        "HandleErrorDefault": ["HandleErrorDefault"],
    }),
    "HandleErrorForTest": ("test", {"HandleError": ["HandleError"], "HandleWarning": ["HandleWarning"]}),
}
# definitions that must not exist twice in the project
DEFINITIONS = {
    "AppError": re.compile(r"\bclass\s+AppError\b"),
    "HandleError": re.compile(r"\binterface\s+HandleError\b"),
    "HandleWarning": re.compile(r"\binterface\s+HandleWarning\b"),
    "RunSuspendCatching": re.compile(r"\bfun\s+(<[^>]*>\s*)?runSuspendCatching\b"),
}
DEFAULT_RULE_PATHS = ["**/*ViewModel.kt", "**/*Repository*.kt", "**/*DataSource*.kt", "**/*UseCase.kt"]
SKIP_DIRS = {".git", ".gradle", "build", ".idea", ".kotlin", "node_modules", ".claude"}


def fail(what, fix, code=1):
    print("ERROR setup: " + what, file=sys.stderr)
    print("FIX: " + fix, file=sys.stderr)
    sys.exit(code)


def parse_layer(value):
    m = re.match(r"^(\w+)=(.+):([^:]+)$", value)
    if not m:
        fail("--layer の形式が不正: " + value,
             "--layer <layer>=<source dir>:<package> の形で渡す (例: --layer domain=domain/src/commonMain/kotlin:com.example.domain.error)")
    layer, src_dir, package = m.groups()
    if layer not in LAYERS:
        fail("未知の layer: " + layer, "layer は " + " / ".join(LAYERS) + " のどれか")
    if not PACKAGE_RE.match(package):
        fail("package 名が不正: " + package, "Kotlin の package 名 (例: com.example.domain.error) を渡す")
    return layer, src_dir, package


def render(file_id, package, packages):
    with open(os.path.join(ASSET_DIR, file_id + ".kt"), encoding="utf-8") as f:
        lines = f.read().split("\n")
    out = []
    in_header = True
    for line in lines:
        if in_header and (line.startswith("// 配置先:") or line.startswith("// TODO: package")):
            continue
        if line.startswith("package "):
            in_header = False
            out.append("package " + package)
            continue
        out.append(line)
    imports = []
    for dep, symbols in FILES[file_id][1].items():
        if dep not in packages:
            continue
        dep_package = packages[dep]
        if dep_package != package:
            imports += ["import %s.%s" % (dep_package, s) for s in symbols]
    if imports:
        idx = next(i for i, l in enumerate(out) if l.startswith("package "))
        existing = [i for i, l in enumerate(out) if l.startswith("import ")]
        if existing:
            block = sorted(set(imports + [out[i] for i in existing]))
            out = out[:existing[0]] + block + [l for i, l in enumerate(out[existing[0]:], existing[0]) if i not in existing]
        else:
            out = out[:idx + 1] + [""] + sorted(imports) + out[idx + 1:]
    return "\n".join(out)


def find_existing(project, destinations):
    found = []
    dest_set = {os.path.abspath(p) for p in destinations}
    for root, dirs, files in os.walk(project):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if not name.endswith(".kt"):
                continue
            path = os.path.abspath(os.path.join(root, name))
            if path in dest_set:
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    text = f.read()
            except (OSError, UnicodeDecodeError):
                continue
            for def_id, pattern in DEFINITIONS.items():
                if pattern.search(text):
                    found.append({"definition": def_id, "path": os.path.relpath(path, project)})
    return found


def build_rule(placed, rule_paths):
    with open(CONVENTIONS, encoding="utf-8") as f:
        body = f.read().rstrip("\n")
    head = ["---", "paths:"] + ['  - "%s"' % p for p in rule_paths] + ["---", ""]
    table = ["", "## 配置先", "",
             "<!-- kmp-error-handling skill の setup が生成した。setup を再実行すると上書きされる -->", "",
             "| ファイル | 層 | パス |", "|---|---|---|"]
    for item in placed:
        table.append("| `%s.kt` | %s | `%s` |" % (item["file"], item["layer"], item["path"]))
    return "\n".join(head) + body + "\n" + "\n".join(table) + "\n"


def main():
    p = argparse.ArgumentParser(description="Place the kmp-error-handling base code and rule.")
    p.add_argument("--project", required=True, help="project root (where .claude/ lives)")
    p.add_argument("--layer", action="append", default=[], help="<layer>=<source dir>:<package> (repeatable)")
    p.add_argument("--skip", action="append", default=[], help="file id to skip (e.g. ErrorHandlingProviders)")
    p.add_argument("--rule-path", action="append", default=None, help="glob for the rule's paths: (repeatable)")
    p.add_argument("--no-rule", action="store_true", help="do not write .claude/rules/kmp-error-handling.md")
    p.add_argument("--force", action="store_true", help="overwrite destination files that differ")
    p.add_argument("--dry-run", action="store_true", help="print the plan without writing")
    a = p.parse_args()

    project = os.path.abspath(a.project)
    if not os.path.isdir(project):
        fail("--project が存在しない: " + a.project, "プロジェクトのルートディレクトリを渡す")
    layers = {}
    for v in a.layer:
        layer, src_dir, package = parse_layer(v)
        layers[layer] = (src_dir, package)
    if "domain" not in layers:
        fail("--layer domain=... が無い", "最低でも domain の置き場所を渡す (他の layer は省略すると domain に置かれる)")
    for s in a.skip:
        if s not in FILES:
            fail("--skip に未知のファイル: " + s, "使えるのは " + " / ".join(FILES))
        if s in ("AppError", "HandleError", "HandleWarning", "RunSuspendCatching"):
            fail(s + " は skip できない", "基盤の型なので必ず置く。既にあるなら setup をやめ、既存のものを規約に合わせる")

    plan = []
    packages = {}
    for file_id, (layer, _) in FILES.items():
        if file_id in a.skip:
            continue
        src_dir, package = layers.get(layer, layers["domain"])
        if not os.path.isabs(src_dir):
            src_dir = os.path.join(project, src_dir)
        dest = os.path.join(src_dir, *package.split("."), file_id + ".kt")
        packages[file_id] = package
        plan.append({"file": file_id, "layer": layer if layer in layers else "domain", "package": package,
                     "dest": dest, "path": os.path.relpath(dest, project)})

    existing = find_existing(project, [x["dest"] for x in plan])
    if existing:
        print(json.dumps({"status": "ACTION_REQUIRED", "existing": existing}, ensure_ascii=False))
        print("ERROR setup: 基盤の型が置き場所の外で既に定義されている", file=sys.stderr)
        print("FIX: 既存の定義を使い続けるか、移すかをユーザーに確認する。置き場所を既存の場所に合わせて再実行してもよい", file=sys.stderr)
        sys.exit(3)

    conflicts = []
    for item in plan:
        item["content"] = render(item["file"], item["package"], packages)
        if os.path.exists(item["dest"]):
            with open(item["dest"], encoding="utf-8") as f:
                current = f.read()
            item["state"] = "unchanged" if current == item["content"] else "differs"
            if item["state"] == "differs":
                conflicts.append(item["path"])
        else:
            item["state"] = "new"
    if conflicts and not a.force:
        print(json.dumps({"status": "CONFLICT", "differs": conflicts}, ensure_ascii=False))
        fail("置き場所に内容の違うファイルが既にある: " + ", ".join(conflicts),
             "手で直した内容を残すならそのファイルを --skip する。上書きしてよいとユーザーが確認したら --force で再実行する", code=2)

    rule_paths = a.rule_path if a.rule_path else DEFAULT_RULE_PATHS
    rule_paths = sorted(set(rule_paths + ["%s/**/*.kt" % os.path.relpath(os.path.dirname(x["dest"]), project) for x in plan]))
    rule_dest = os.path.join(project, RULE_REL)

    for item in plan:
        action = {"new": "CREATE", "differs": "OVERWRITE", "unchanged": "KEEP"}[item["state"]]
        print("%s %s" % (action, item["path"]))
    if not a.no_rule:
        print("WRITE %s (paths: %s)" % (RULE_REL, ", ".join(rule_paths)))

    if not a.dry_run:
        for item in plan:
            if item["state"] == "unchanged":
                continue
            os.makedirs(os.path.dirname(item["dest"]), exist_ok=True)
            with open(item["dest"], "w", encoding="utf-8") as f:
                f.write(item["content"])
        if not a.no_rule:
            os.makedirs(os.path.dirname(rule_dest), exist_ok=True)
            with open(rule_dest, "w", encoding="utf-8") as f:
                f.write(build_rule(plan, rule_paths))

    todos = []
    for item in plan:
        for n, line in enumerate(item["content"].split("\n"), 1):
            if "TODO" in line:
                todos.append("%s:%d" % (item["path"], n))
    result = {
        "status": "DRY_RUN" if a.dry_run else "OK",
        "files": [{"file": x["file"], "path": x["path"], "package": x["package"], "state": x["state"]} for x in plan],
        "rule": None if a.no_rule else RULE_REL,
        "todos": todos,
    }
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
