#!/usr/bin/env python3
"""Moves one Kotlin file of model types into :domain:model and fixes the references across the project.

What it does:
  1. Writes --file to <--model>/<--package path>/<same file name> with the new package line, and deletes the old file
  2. In every other .kt file of the project (tests included):
     - `import old.pkg.Name` -> `import new.pkg.Name` (aliases kept)
     - a file in the old package (or with `import old.pkg.*`) that uses Name gets `import new.pkg.Name`
     - fully qualified `old.pkg.Name` in code -> `new.pkg.Name`
  3. The moved file gets imports for the types of the old package it used without an import. Those are listed in
     "old_package_dependencies": :domain:model must not depend on that module, so move them too or change the model
  4. Lists the modules that now use the moved types but whose build file does not mention domain:model
     ("modules_without_model_dependency"); add the dependency there

The last line of stdout is a single-line JSON result. Exit codes: 0 ok / 1 invalid arguments (see FIX: on stderr).
Standard library only. Run it as-is; do not edit or reimplement it. Commit or stash before running it: it rewrites files.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kt  # noqa: E402
from inventory import module_of  # noqa: E402

PACKAGE_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)*$")


def fail(what, fix):
    print("ERROR move: " + what, file=sys.stderr)
    print("FIX: " + fix, file=sys.stderr)
    sys.exit(1)


def add_imports(text, imports):
    """Adds import lines, keeping one sorted import block."""
    imports = [i for i in imports if not re.search(r"^import\s+%s\s*$" % re.escape(i), text, re.M)]
    if not imports:
        return text
    lines = text.split("\n")
    import_idx = [i for i, l in enumerate(lines) if l.startswith("import ")]
    new_lines = ["import " + i for i in imports]
    if import_idx:
        first, last = import_idx[0], import_idx[-1]
        block = lines[first:last + 1]
        if all(l.startswith("import ") or not l.strip() for l in block):
            merged = sorted(set([l for l in block if l.strip()] + new_lines))
            return "\n".join(lines[:first] + merged + lines[last + 1:])
        return "\n".join(lines[:last + 1] + new_lines + lines[last + 1:])
    pkg_idx = next((i for i, l in enumerate(lines) if l.startswith("package ")), None)
    if pkg_idx is None:
        return "\n".join(sorted(new_lines) + [""] + lines)
    return "\n".join(lines[:pkg_idx + 1] + [""] + sorted(new_lines) + lines[pkg_idx + 1:])


def main():
    p = argparse.ArgumentParser(description="Move a file of model types into :domain:model.")
    p.add_argument("--project", required=True, help="project root")
    p.add_argument("--file", required=True, help="the .kt file to move (relative to --project)")
    p.add_argument("--model", required=True, help="source dir of :domain:model (relative to --project)")
    p.add_argument("--package", required=True, help="package in :domain:model (e.g. com.example.domain.model.shop)")
    p.add_argument("--dry-run", action="store_true", help="print the plan without writing")
    a = p.parse_args()

    project = os.path.abspath(a.project)
    src = os.path.join(project, a.file)
    if not os.path.isfile(src) or not src.endswith(".kt"):
        fail("--file が .kt ファイルでない: " + a.file, "移す model の .kt ファイルをプロジェクトのルートからの相対パスで渡す")
    if not PACKAGE_RE.match(a.package):
        fail("--package が不正: " + a.package, "Kotlin の package 名 (例: com.example.domain.model.shop) を渡す")
    model_root = os.path.join(project, a.model)
    if not os.path.isdir(model_root):
        fail("--model が存在しない: " + a.model, ":domain:model の source set のディレクトリを渡す")
    if os.path.abspath(src).startswith(os.path.abspath(model_root) + os.sep):
        fail("--file は既に :domain:model の中にある", "別の package に移すだけなら IDE のリファクタリングを使う")
    dest = os.path.join(model_root, *a.package.split("."), os.path.basename(src))
    if os.path.exists(dest):
        fail("移動先に同名のファイルがある: " + os.path.relpath(dest, project), "ファイル名か --package を変える")

    text = kt.read(src)
    old_pkg = kt.package_of(text)
    names = [t["name"] for t in kt.top_level_types(text)]
    if not names:
        fail("--file に top-level の型が無い", "data class などを宣言したファイルを渡す")
    new_pkg = a.package
    src_module = module_of(project, src)

    # what the moved file used from the old package without importing it
    old_pkg_names = {}
    for path in kt.walk_kt(project):
        if path == src:
            continue
        other = kt.read(path)
        if kt.package_of(other) == old_pkg:
            for t in kt.top_level_types(other):
                old_pkg_names[t["name"]] = path
    moved_deps = sorted(n for n in old_pkg_names if n not in names and kt.references(text, n))
    moved = re.sub(r"^package\s+[\w.]+", "package " + new_pkg, text, count=1, flags=re.M) if old_pkg else "package %s\n\n%s" % (new_pkg, text)
    moved = add_imports(moved, ["%s.%s" % (old_pkg, n) for n in moved_deps])

    changed = {}
    for path in kt.walk_kt(project):
        if path == src:
            continue
        original = kt.read(path)
        updated = original
        pkg = kt.package_of(updated)
        imports = kt.imports_of(updated)
        to_add = []
        for name in names:
            old_fq, new_fq = "%s.%s" % (old_pkg, name), "%s.%s" % (new_pkg, name)
            updated = re.sub(r"^import\s+%s\b" % re.escape(old_fq), "import " + new_fq, updated, flags=re.M)
            body = "\n".join(l for l in updated.split("\n") if not l.startswith(("import ", "package ")))
            if re.search(r"(?<![\w.])%s\b" % re.escape(old_fq), kt.strip_comments(body)):
                updated = re.sub(r"(?<![\w.])%s\b" % re.escape(old_fq), new_fq, updated)
            if new_fq in kt.imports_of(updated) or pkg == new_pkg:
                continue
            if (pkg == old_pkg or (old_pkg + ".*") in imports) and kt.references(updated, name):
                to_add.append(new_fq)
        updated = add_imports(updated, to_add)
        if updated != original:
            changed[path] = updated

    users = {module_of(project, p) for p in changed}
    model_module = module_of(project, dest)
    missing_dep = []
    for module in sorted(users - {model_module}):
        module_dir = project if module == ":" else os.path.join(project, *module.strip(":").split(":"))
        build = next((os.path.join(module_dir, b) for b in ("build.gradle.kts", "build.gradle")
                      if os.path.exists(os.path.join(module_dir, b))), None)
        if build is None or not re.search(r"domain[:.]model\b", kt.read(build)):
            missing_dep.append(module)

    print("%s %s -> %s" % ("PLAN" if a.dry_run else "MOVE", os.path.relpath(src, project), os.path.relpath(dest, project)))
    for path in sorted(changed):
        print("%s %s" % ("PLAN" if a.dry_run else "UPDATE", os.path.relpath(path, project)))
    if not a.dry_run:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(moved)
        os.remove(src)
        for path, content in changed.items():
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)

    print(json.dumps({
        "status": "DRY_RUN" if a.dry_run else "OK",
        "moved": {"from": os.path.relpath(src, project), "to": os.path.relpath(dest, project), "types": names,
                  "from_module": src_module},
        "updated": sorted(os.path.relpath(p, project) for p in changed),
        "old_package_dependencies": ["%s.%s" % (old_pkg, n) for n in moved_deps],
        "modules_without_model_dependency": missing_dep,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
