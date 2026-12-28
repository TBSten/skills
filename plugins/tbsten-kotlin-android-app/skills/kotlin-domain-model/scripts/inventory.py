#!/usr/bin/env python3
"""Lists the model-like types that live outside :domain:model, with the modules that use them.

A candidate is a top-level data class / value class / enum class / sealed class / sealed interface / data object
outside --model and outside test source sets. For each one it prints:
  module       the Gradle module path of the file (":feature:item")
  used_by      the other modules that use it (import, same package, or star import + name)
  hint         layer   : the name ends with a layer word (Dto, Entity, Response, UiState, Event, Args ...) -> usually stays in its layer
               shared  : used by two or more modules -> a strong candidate for :domain:model
               local   : used only in its own module -> move when it is a business concept, keep when it is a detail of the module
The AI decides what to move; this script does not move anything (move_model.py does).

Output: one line per candidate ("<hint> <Name> <module> <path>:<line> used_by=<modules>"), then a single-line JSON.
Standard library only. Run it as-is; do not edit or reimplement it.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kt  # noqa: E402

CANDIDATE_KINDS = ("data class", "value class", "enum class", "sealed class", "sealed interface", "data object")
LAYER_SUFFIX = re.compile(
    r"(Dto|DTO|Entity|Response|Request|Json|Table|Record|Row|UiState|State|UiModel|Ui|ViewState|Event|Action|Effect|"
    r"Intent|Args|Arguments|Route|Screen|Destination|Params|Param|Config|Settings|Module|Component)$"
)


def module_of(project, path):
    current = os.path.dirname(path)
    while True:
        if os.path.exists(os.path.join(current, "build.gradle.kts")) or os.path.exists(os.path.join(current, "build.gradle")):
            rel = os.path.relpath(current, project)
            return ":" if rel == "." else ":" + rel.replace(os.sep, ":")
        if os.path.abspath(current) == os.path.abspath(project) or current == os.path.dirname(current):
            return ":"
        current = os.path.dirname(current)


def main():
    p = argparse.ArgumentParser(description="List model-like types outside :domain:model.")
    p.add_argument("--project", required=True, help="project root")
    p.add_argument("--model", required=True, help="source dir of :domain:model (relative to --project); its types are not listed")
    a = p.parse_args()

    project = os.path.abspath(a.project)
    model_root = os.path.abspath(os.path.join(project, a.model))
    if not os.path.isdir(project):
        print("ERROR inventory: --project が存在しない: " + a.project, file=sys.stderr)
        print("FIX: プロジェクトのルートを渡す", file=sys.stderr)
        sys.exit(1)

    files = []
    for path in kt.walk_kt(project):
        text = kt.read(path)
        files.append({
            "path": path,
            "module": module_of(project, path),
            "package": kt.package_of(text),
            "imports": kt.imports_of(text),
            "text": text,
            "test": kt.is_test_path(os.path.relpath(path, project)),
            "in_model": os.path.abspath(path).startswith(model_root + os.sep),
        })

    candidates = []
    for f in files:
        if f["test"] or f["in_model"]:
            continue
        for t in kt.top_level_types(f["text"]):
            if t["kind"] not in CANDIDATE_KINDS:
                continue
            fq = "%s.%s" % (f["package"], t["name"]) if f["package"] else t["name"]
            used_by = set()
            for other in files:
                if other["path"] == f["path"] or other["module"] == f["module"]:
                    continue
                uses = fq in other["imports"] or (
                    (other["package"] == f["package"] or (f["package"] + ".*") in other["imports"])
                    and kt.references(other["text"], t["name"])
                ) or fq in kt.strip_comments(other["text"])
                if uses:
                    used_by.add(other["module"])
            if LAYER_SUFFIX.search(t["name"]):
                hint = "layer"
            elif used_by:
                hint = "shared"
            else:
                hint = "local"
            candidates.append({
                "name": t["name"],
                "kind": t["kind"],
                "qualified_name": fq,
                "module": f["module"],
                "path": "%s:%d" % (os.path.relpath(f["path"], project), t["line"]),
                "used_by": sorted(used_by),
                "hint": hint,
            })

    order = {"shared": 0, "local": 1, "layer": 2}
    candidates.sort(key=lambda c: (order[c["hint"]], c["module"], c["name"]))
    for c in candidates:
        print("%s %s %s %s used_by=%s" % (c["hint"], c["name"], c["module"], c["path"], ",".join(c["used_by"]) or "-"))
    print(json.dumps({"status": "OK", "candidates": candidates}, ensure_ascii=False))


if __name__ == "__main__":
    main()
