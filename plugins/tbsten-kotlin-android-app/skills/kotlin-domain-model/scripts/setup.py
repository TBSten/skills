#!/usr/bin/env python3
"""Places the Samples / ArbFactory base code into the :domain:model:testing module and writes the path-triggered rule.

What it does (idempotent):
  1. Preflight: looks for existing Samples / ArbFactory definitions outside the destination (exit 3 when found)
  2. Copies assets/kotlin/{Samples,ArbFactory}.kt to <testing source dir>/<package path>/, replaces the package
     and drops the "配置先 / TODO: package" header
     With --ksp: also GenerateArb.kt to the same place, and the KSP processor (assets/ksp/) to the processor module dir
     (build.gradle.kts only when the module has none; an existing one is left as it is)
  3. Writes <project>/.claude/rules/kotlin-domain-model.md: paths frontmatter + references/conventions.md
     + a table of where the model module and the base code are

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
RULE_REL = os.path.join(".claude", "rules", "kotlin-domain-model.md")
KSP_DIR = os.path.join(SKILL_DIR, "assets", "ksp")
FILES = ["Samples", "ArbFactory"]
KSP_OPTION = "kotlinDomainModel.generateArb"
SERVICE = "com.google.devtools.ksp.processing.SymbolProcessorProvider"
PACKAGE_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)*$")
DEFINITIONS = {
    "Samples": re.compile(r"\babstract\s+class\s+Samples\s*<"),
    "ArbFactory": re.compile(r"\binterface\s+ArbFactory\s*<"),
}
SKIP_DIRS = {".git", ".gradle", "build", ".idea", ".kotlin", "node_modules", ".claude"}


def fail(what, fix, code=1):
    print("ERROR setup: " + what, file=sys.stderr)
    print("FIX: " + fix, file=sys.stderr)
    sys.exit(code)


def render(file_id, package, asset=None):
    with open(asset or os.path.join(ASSET_DIR, file_id + ".kt"), encoding="utf-8") as f:
        lines = f.read().split("\n")
    out = []
    in_header = True
    for line in lines:
        if in_header and line.startswith("// 配置先:"):
            continue
        if line.startswith("package "):
            in_header = False
            out.append("package " + package)
            continue
        out.append(line)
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


def build_rule(rule_paths, model_dir, testing_files, ksp):
    with open(CONVENTIONS, encoding="utf-8") as f:
        body = f.read().rstrip("\n")
    head = ["---", "paths:"] + ['  - "%s"' % p for p in rule_paths] + ["---", ""]
    table = ["", "## 配置先", "",
             "<!-- kotlin-domain-model skill の setup が生成した。setup を再実行すると上書きされる -->", "",
             "| もの | パス |", "|---|---|",
             "| `:domain:model` の source set | `%s` |" % model_dir]
    for item in testing_files:
        table.append("| `%s` | `%s` |" % (os.path.basename(item["path"]), item["path"]))
    table += ["", "Arb の生成: " + ("KSP (`@GenerateArb`) を使う" if ksp else "KSP は使わない (`arbitrary { }` を手で書く)")]
    return "\n".join(head) + body + "\n" + "\n".join(table) + "\n"


def main():
    p = argparse.ArgumentParser(description="Place the Samples / ArbFactory base code and the kotlin-domain-model rule.")
    p.add_argument("--project", required=True, help="project root (where .claude/ lives)")
    p.add_argument("--model", required=True, help="source dir of :domain:model (e.g. domain/model/src/commonMain/kotlin)")
    p.add_argument("--testing", required=True,
                   help="<source dir>:<package> of :domain:model:testing (e.g. domain/model/testing/src/commonMain/kotlin:com.example.domain.model.testing)")
    p.add_argument("--ksp", default=None,
                   help="<module dir>:<package> of the KSP processor module that generates Arb factories (e.g. domain/model/testing/processor:com.example.domain.model.testing.processor). Omit when the project does not use KSP for Arb")
    p.add_argument("--rule-path", action="append", default=[], help="extra glob for the rule's paths: (repeatable)")
    p.add_argument("--no-rule", action="store_true", help="do not write .claude/rules/kotlin-domain-model.md")
    p.add_argument("--force", action="store_true", help="overwrite destination files that differ")
    p.add_argument("--dry-run", action="store_true", help="print the plan without writing")
    a = p.parse_args()

    project = os.path.abspath(a.project)
    if not os.path.isdir(project):
        fail("--project が存在しない: " + a.project, "プロジェクトのルートディレクトリを渡す")
    m = re.match(r"^(.+):([^:]+)$", a.testing)
    if not m:
        fail("--testing の形式が不正: " + a.testing,
             "--testing <source dir>:<package> の形で渡す (例: domain/model/testing/src/main/kotlin:com.example.domain.model.testing)")
    testing_dir, package = m.groups()
    if not PACKAGE_RE.match(package):
        fail("package 名が不正: " + package, "Kotlin の package 名 (例: com.example.domain.model.testing) を渡す")
    model_dir = os.path.relpath(os.path.join(project, a.model), project)
    if model_dir.startswith(".."):
        fail("--model がプロジェクトの外: " + a.model, "プロジェクトのルートからの相対パスで :domain:model の source set を渡す")

    plan = []
    for file_id in FILES + (["GenerateArb"] if a.ksp else []):
        dest = os.path.join(project, testing_dir, *package.split("."), file_id + ".kt")
        plan.append({"file": file_id, "dest": dest, "path": os.path.relpath(dest, project),
                     "content": render(file_id, package)})
    if a.ksp:
        km = re.match(r"^(.+):([^:]+)$", a.ksp)
        if not km or not PACKAGE_RE.match(km.group(2)):
            fail("--ksp の形式が不正: " + a.ksp,
                 "--ksp <module dir>:<package> の形で渡す (例: domain/model/testing/processor:com.example.domain.model.testing.processor)")
        ksp_dir, ksp_package = km.groups()
        ksp_root = os.path.join(project, ksp_dir)
        kotlin_assets = os.path.join(KSP_DIR, "src", "main", "kotlin")
        for name in sorted(os.listdir(kotlin_assets)):
            dest = os.path.join(ksp_root, "src", "main", "kotlin", *ksp_package.split("."), name)
            plan.append({"file": name[:-3], "dest": dest, "path": os.path.relpath(dest, project),
                         "content": render(name[:-3], ksp_package, os.path.join(kotlin_assets, name))})
        dest = os.path.join(ksp_root, "src", "main", "resources", "META-INF", "services", SERVICE)
        plan.append({"file": "META-INF/services", "dest": dest, "path": os.path.relpath(dest, project),
                     "content": ksp_package + ".GenerateArbProcessorProvider\n"})
        dest = os.path.join(ksp_root, "build.gradle.kts")
        if not os.path.exists(dest) and not os.path.exists(os.path.join(ksp_root, "build.gradle")):
            with open(os.path.join(KSP_DIR, "build.gradle.kts"), encoding="utf-8") as f:
                plan.append({"file": "build.gradle.kts", "dest": dest, "path": os.path.relpath(dest, project),
                             "content": f.read()})

    existing = find_existing(project, [x["dest"] for x in plan])
    if existing:
        print(json.dumps({"status": "ACTION_REQUIRED", "existing": existing}, ensure_ascii=False))
        print("ERROR setup: Samples / ArbFactory が置き場所の外で既に定義されている", file=sys.stderr)
        print("FIX: 既存の定義を使い続けるか、移すかをユーザーに確認する。置き場所を既存の場所に合わせて再実行してもよい", file=sys.stderr)
        sys.exit(3)

    conflicts = []
    for item in plan:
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
             "上書きしてよいとユーザーが確認したら --force で再実行する", code=2)

    testing_root = os.path.relpath(os.path.join(project, testing_dir), project)
    rule_paths = sorted(set(["%s/**/*.kt" % model_dir, "%s/**/*.kt" % testing_root] + a.rule_path))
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
                f.write(build_rule(rule_paths, model_dir, plan, bool(a.ksp)))

    result = {
        "status": "DRY_RUN" if a.dry_run else "OK",
        "files": [{"file": x["file"], "path": x["path"], "state": x["state"]} for x in plan],
        "rule": None if a.no_rule else RULE_REL,
        "ksp_arg": {KSP_OPTION: package + ".GenerateArb"} if a.ksp else None,
    }
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
