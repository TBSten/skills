#!/usr/bin/env python3
"""Sets up Tuple utility generation in a Gradle (Kotlin DSL) module.

What it does (idempotent):
  1. Looks for pre-existing Tuple definitions in the module (preflight)
  2. Copies assets/kotlin-tuple.gradle.kts to <root>/gradle/kotlin-tuple.gradle.kts
  3. Writes a managed block (between marker comments) at the end of <module>/build.gradle.kts
     that configures and applies the script. With --auto-generate it also adds build/generated to the
     source set so that every compile regenerates; without it (default) the code is generated only when
     the generateTuple task is run, into src/<sourceSet>/kotlin/<package> (and is committed)

The last line of stdout is a single-line JSON result. Exit codes:
  0 ok / 1 invalid arguments or unsupported project (see FIX: on stderr) /
  2 the target files already exist and this module was not set up yet (rerun with --force after confirming) /
  3 ACTION_REQUIRED (pre-existing Tuple definitions elsewhere; see "existing" in the JSON)

Standard library only. Run it as-is; do not edit or reimplement it.
"""
import argparse
import json
import os
import re
import shutil
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "assets", "kotlin-tuple.gradle.kts"))
SCRIPT_NAME = "kotlin-tuple.gradle.kts"
BEGIN = "// >>> kotlin-tuple (managed by the kotlin-tuple skill; rerun its setup script to change)"
END = "// <<< kotlin-tuple"
MIN_MAX, MAX_MAX, DEFAULT_MAX = 4, 99, 20
PACKAGE_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)*$")
ALL_PARTS = ["tuple", "factory", "tolist", "serializer", "awaitall", "awaitcatching", "allnotnull", "result"]
REQUIRED_PARTS = ["tuple", "factory"]
PART_FILES = {
    "tuple": ["Tuple.kt"],
    "factory": ["TupleFactory.kt"],
    "tolist": ["TupleToList.kt"],
    "serializer": ["AbstractTupleSerializer.kt", "TupleSerializer.kt"],
    "awaitall": ["AwaitAll.kt"],
    "awaitcatching": ["AwaitAllCatching.kt"],
    "allnotnull": ["AllNotNullOrNull.kt"],
    "result": ["TupleResult.kt"],
}
DEPENDENCIES = {
    "serializer": ["kotlinx-serialization plugin", "kotlinx-serialization-json"],
    "awaitall": ["kotlinx-coroutines-core"],
    "awaitcatching": ["kotlinx-coroutines-core"],
}


def fail(what, fix, code=1):
    print("ERROR setup: " + what, file=sys.stderr)
    print("FIX: " + fix, file=sys.stderr)
    sys.exit(code)


def find_root(module_dir):
    d = os.path.abspath(module_dir)
    while True:
        if any(os.path.isfile(os.path.join(d, f)) for f in ("settings.gradle.kts", "settings.gradle")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def strip_block(text):
    pattern = re.compile(r"\n*" + re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", re.S)
    return pattern.sub("\n", text).rstrip("\n") + "\n"


def detect_source_set(build_text):
    body = strip_block(build_text)
    if re.search(r"multiplatform", body, re.I):
        return "commonMain"
    if re.search(r"kotlin\(\s*\"jvm\"\s*\)|kotlin[.\-_]?jvm|org\.jetbrains\.kotlin\.jvm", body, re.I):
        return "main"
    return None


def looks_android_only(build_text):
    body = strip_block(build_text)
    return re.search(r"com\.android\.|android[.\-_]?(application|library)", body, re.I) is not None \
        and not re.search(r"multiplatform", body, re.I)


def scan_existing(module_dir, target_dir):
    """Pre-existing Tuple definitions / tuple directories under <module>/src."""
    matches = []
    src = os.path.join(module_dir, "src")
    decl_re = re.compile(r"(?:data class|data object|typealias)\s+Tuple\d")
    target = os.path.abspath(target_dir)
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in (".git", "build", ".gradle")]
        for d in dirs:
            path = os.path.join(root, d)
            if d.lower().startswith("tuple") and os.path.abspath(path) != target:
                matches.append({"path": path, "kind": "directory"})
        for f in files:
            if not f.endswith(".kt"):
                continue
            path = os.path.join(root, f)
            try:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    if decl_re.search(fh.read()):
                        matches.append({"path": path, "kind": "tuple-definition"})
            except OSError:
                continue
    for m in matches:
        p = os.path.abspath(m["path"])
        m["insideTarget"] = p == target or p.startswith(target + os.sep)
        m["path"] = os.path.relpath(p, module_dir)
    return matches


def kotlin_string(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$") + '"'


def render_block(package, max_n, parts, source_set, auto_generate, script_rel):
    lines = [
        BEGIN,
        'extra["kotlinTuple.package"] = ' + kotlin_string(package),
        'extra["kotlinTuple.maxSize"] = %d' % max_n,
        'extra["kotlinTuple.parts"] = ' + kotlin_string(",".join(parts)),
        'extra["kotlinTuple.sourceSet"] = ' + kotlin_string(source_set),
        'extra["kotlinTuple.autoGenerate"] = ' + ("true" if auto_generate else "false"),
        "apply(from = rootProject.file(%s))" % kotlin_string(script_rel),
    ]
    if auto_generate:
        lines.append('kotlin.sourceSets.getByName(%s).kotlin.srcDir(tasks.named("generateTuple"))'
                     % kotlin_string(source_set))
    lines.append(END)
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--module-dir", required=True, help="directory that has the module's build.gradle.kts")
    p.add_argument("--package", required=True, help="package of the generated Tuple files")
    p.add_argument("--max", type=int, default=DEFAULT_MAX, help="max Tuple size N (4..99, default 20)")
    p.add_argument("--parts", default=",".join(ALL_PARTS),
                   help="comma-separated: %s (default: all; tuple,factory are always included)" % ",".join(ALL_PARTS))
    p.add_argument("--source-set", default="auto", help="auto / commonMain / main / any Kotlin source set name")
    p.add_argument("--auto-generate", action="store_true",
                   help="regenerate into build/generated on every compile (default: only when the task is run, into src)")
    p.add_argument("--ignore-existing", action="store_true",
                   help="proceed even if pre-existing Tuple definitions are found elsewhere in the module")
    p.add_argument("--force", action="store_true",
                   help="set up even if the target files already exist (generateTuple will overwrite them)")
    p.add_argument("--root-dir", help="Gradle root (default: nearest ancestor with settings.gradle[.kts])")
    a = p.parse_args()

    module_dir = os.path.abspath(a.module_dir)
    build_file = os.path.join(module_dir, "build.gradle.kts")
    if not os.path.isfile(build_file):
        if os.path.isfile(os.path.join(module_dir, "build.gradle")):
            fail("%s uses the Groovy DSL (build.gradle)" % module_dir,
                 "only Kotlin DSL (build.gradle.kts) is supported; convert the module or set it up by hand")
        fail("%s has no build.gradle.kts" % module_dir, "pass the module directory that has build.gradle.kts as --module-dir")
    if not PACKAGE_RE.match(a.package):
        fail("--package %r is not a valid Kotlin package" % a.package, "pass a dotted package such as com.example.tuple")
    if not MIN_MAX <= a.max <= MAX_MAX:
        fail("--max %d is out of range" % a.max, "pass a number in %d..%d" % (MIN_MAX, MAX_MAX))
    requested = [x.strip() for x in a.parts.split(",") if x.strip()]
    unknown = [x for x in requested if x not in ALL_PARTS]
    if unknown:
        fail("unknown part(s): %s" % ", ".join(unknown), "valid parts are: %s" % ", ".join(ALL_PARTS))
    parts = [x for x in ALL_PARTS if x in requested or x in REQUIRED_PARTS]

    root = os.path.abspath(a.root_dir) if a.root_dir else find_root(module_dir)
    if not root or not os.path.isdir(root):
        fail("could not find the Gradle root (settings.gradle[.kts]) above %s" % module_dir, "pass --root-dir")

    with open(build_file, encoding="utf-8") as fh:
        build_text = fh.read()
    already_set_up = BEGIN in build_text

    source_set = a.source_set
    if source_set == "auto":
        if looks_android_only(build_text):
            fail("%s looks like an Android-only module" % build_file,
                 "this setup is verified only for Kotlin/JVM and Kotlin Multiplatform modules; "
                 "use a KMP / JVM module, or pass --source-set explicitly at your own risk")
        source_set = detect_source_set(build_text)
        if source_set is None:
            fail("could not tell whether %s is Kotlin Multiplatform or Kotlin/JVM (plugins may come from a convention plugin)" % build_file,
                 "pass --source-set commonMain (KMP) or --source-set main (JVM)")

    target_dir = os.path.join(module_dir, "src", source_set, "kotlin", *a.package.split("."))
    existing = scan_existing(module_dir, target_dir)
    # 自動生成では src の中の Tuple はすべて重複になる。手動生成では生成先の中にあるものは上書き対象
    blocking = [m for m in existing if a.auto_generate or not m["insideTarget"]]
    if blocking and not a.ignore_existing:
        print(json.dumps({"status": "ACTION_REQUIRED", "reason": "existing-tuple-definitions",
                          "existing": existing}, ensure_ascii=False))
        print("NEXT: nothing was changed. Ask the user whether to (a) keep both (rerun with --ignore-existing), "
              "(b) use a different --package, or (c) cancel, and name the files in `existing`. Do not add --ignore-existing, "
              "delete or edit those files before the user answers. If the user cannot answer now, stop here: change no file "
              "and put this question in your final message.", file=sys.stderr)
        sys.exit(3)

    target_files = [f for part in parts for f in PART_FILES[part]]
    overwrites = [os.path.relpath(os.path.join(target_dir, f), module_dir)
                  for f in target_files if os.path.isfile(os.path.join(target_dir, f))]
    if overwrites and not a.auto_generate and not already_set_up and not a.force:
        fail("the target files already exist: %s" % ", ".join(overwrites),
             "confirm with the user that generateTuple may overwrite them, then rerun with --force. Do not add --force "
             "before the user answers; if the user cannot answer now, stop here and put the question in your final message",
             code=2)
    stale = [os.path.relpath(os.path.join(target_dir, f), module_dir)
             for part in ALL_PARTS if part not in parts for f in PART_FILES[part]
             if os.path.isfile(os.path.join(target_dir, f))]

    # 1. the script plugin
    gradle_dir = os.path.join(root, "gradle")
    os.makedirs(gradle_dir, exist_ok=True)
    dest = os.path.join(gradle_dir, SCRIPT_NAME)
    with open(ASSET, encoding="utf-8") as fh:
        asset = fh.read()
    old = None
    if os.path.isfile(dest):
        with open(dest, encoding="utf-8") as fh:
            old = fh.read()
    if old != asset:
        shutil.copyfile(ASSET, dest)
    script_state = "created" if old is None else ("unchanged" if old == asset else "updated")

    # 2. the managed block in build.gradle.kts
    block = render_block(a.package, a.max, parts, source_set, a.auto_generate, "gradle/" + SCRIPT_NAME)
    new_text = strip_block(build_text) + "\n" + block
    build_state = "unchanged" if new_text == build_text else "updated"
    if build_state == "updated":
        with open(build_file, "w", encoding="utf-8") as fh:
            fh.write(new_text)

    if a.auto_generate:
        out_dir = os.path.join(module_dir, "build", "generated", "kotlinTuple", "kotlin", *a.package.split("."))
    else:
        out_dir = target_dir
    module_rel = os.path.relpath(module_dir, root)
    gradle_path = ":" if module_rel == "." else ":" + module_rel.replace(os.sep, ":") + ":"
    deps = sorted({d for part in parts for d in DEPENDENCIES.get(part, [])})
    print(json.dumps({
        "status": "ok",
        "script": {"path": os.path.relpath(dest, root), "state": script_state},
        "buildFile": {"path": os.path.relpath(build_file, root), "state": build_state},
        "sourceSet": source_set,
        "package": a.package,
        "max": a.max,
        "parts": parts,
        "autoGenerate": a.auto_generate,
        "files": [os.path.relpath(os.path.join(out_dir, f), root) for f in target_files],
        "generateTask": gradle_path + "generateTuple",
        "requiredDependencies": deps,
        "existing": existing,
        "staleFiles": stale,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
