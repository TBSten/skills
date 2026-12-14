#!/usr/bin/env python3
"""Sets up cartesianProduct(...) code generation in a Gradle (Kotlin DSL) module.

What it does (idempotent):
  1. Copies assets/cartesian-product.gradle.kts to <root>/gradle/cartesian-product.gradle.kts
  2. Detects kotlin-tuple style Tuple classes in the module (for the Tuple-returning overloads)
  3. Writes a managed block (between marker comments) at the end of <module>/build.gradle.kts
     that configures and applies the script and adds the generated dir to the source set

The last line of stdout is a single-line JSON result. Exit codes:
  0 ok / 1 invalid arguments or unsupported project (see FIX: on stderr) /
  3 ACTION_REQUIRED (a decision is needed; see "reason" in the JSON)

Standard library only. Run it as-is; do not edit or reimplement it.
"""
import argparse
import json
import os
import re
import shutil
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "assets", "cartesian-product.gradle.kts"))
SCRIPT_NAME = "cartesian-product.gradle.kts"
BEGIN = "// >>> kotlin-cartesian-product (managed by the kotlin-cartesian-product skill; rerun its setup script to change)"
END = "// <<< kotlin-cartesian-product"
MIN_ARITY, MAX_ARITY, DEFAULT_ARITY = 2, 20, 6
PACKAGE_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)*$")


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


def scan_tuples(module_dir):
    """Returns {package: max N} of `data class TupleN` declared under <module>/src."""
    found = {}
    src = os.path.join(module_dir, "src")
    decl = re.compile(r"data class\s+Tuple(\d+)\s*<")
    pkg_re = re.compile(r"^\s*package\s+([\w.]+)", re.M)
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in ("build", ".gradle")]
        for f in files:
            if not f.endswith(".kt"):
                continue
            try:
                with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError:
                continue
            ns = [int(n) for n in decl.findall(text)]
            if not ns:
                continue
            m = pkg_re.search(text)
            pkg = m.group(1) if m else ""
            found[pkg] = max(found.get(pkg, 0), *ns)
    return found


def scan_existing_functions(module_dir):
    """Paths (relative to the module) of hand-written `fun ... cartesianProduct(` under <module>/src."""
    found = []
    src = os.path.join(module_dir, "src")
    fun_re = re.compile(r"\bfun\s+(?:<[^>]*>\s*)?(?:[\w.<>?, ]+\.)?cartesianProduct\s*\(")
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in ("build", ".gradle")]
        for f in files:
            if f.endswith(".kt"):
                path = os.path.join(root, f)
                try:
                    with open(path, encoding="utf-8", errors="replace") as fh:
                        if fun_re.search(fh.read()):
                            found.append(os.path.relpath(path, module_dir))
                except OSError:
                    continue
    return sorted(found)


def kotlin_string(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$") + '"'


def render_block(package, max_arity, tuple_package, source_set, script_rel):
    lines = [BEGIN, 'extra["cartesianProduct.package"] = ' + kotlin_string(package),
             'extra["cartesianProduct.maxArity"] = %d' % max_arity]
    if tuple_package:
        lines.append('extra["cartesianProduct.tuplePackage"] = ' + kotlin_string(tuple_package))
    lines += [
        "apply(from = rootProject.file(%s))" % kotlin_string(script_rel),
        'kotlin.sourceSets.getByName(%s).kotlin.srcDir(tasks.named("generateCartesianProduct"))' % kotlin_string(source_set),
        END,
    ]
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--module-dir", required=True, help="directory that has the module's build.gradle.kts")
    p.add_argument("--package", required=True, help="package of the generated CartesianProduct.kt")
    p.add_argument("--max", type=int, default=DEFAULT_ARITY, help="max number of arguments (2..20, default 6)")
    p.add_argument("--tuple-package", default="auto",
                   help="auto (detect kotlin-tuple's Tuple in the module) / none / a package name")
    p.add_argument("--source-set", default="auto", help="auto / commonMain / main / any Kotlin source set name")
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
        fail("--package %r is not a valid Kotlin package" % a.package, "pass a dotted package such as com.example.util")
    if not MIN_ARITY <= a.max <= MAX_ARITY:
        fail("--max %d is out of range" % a.max, "pass a number in %d..%d" % (MIN_ARITY, MAX_ARITY))

    root = os.path.abspath(a.root_dir) if a.root_dir else find_root(module_dir)
    if not root or not os.path.isdir(root):
        fail("could not find the Gradle root (settings.gradle[.kts]) above %s" % module_dir, "pass --root-dir")

    with open(build_file, encoding="utf-8") as fh:
        build_text = fh.read()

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

    tuples = scan_tuples(module_dir)
    tuple_package = None
    if a.tuple_package == "auto":
        if len(tuples) > 1:
            print(json.dumps({"status": "ACTION_REQUIRED", "reason": "multiple-tuple-packages",
                              "tuples": tuples}, ensure_ascii=False))
            sys.exit(3)
        if tuples:
            tuple_package = next(iter(tuples))
    elif a.tuple_package != "none":
        if not PACKAGE_RE.match(a.tuple_package):
            fail("--tuple-package %r is not a valid Kotlin package" % a.tuple_package, "pass auto, none or a dotted package")
        tuple_package = a.tuple_package
    if tuple_package is not None and tuple_package in tuples and a.max > tuples[tuple_package] and a.max >= 4:
        print(json.dumps({"status": "ACTION_REQUIRED", "reason": "max-exceeds-tuple",
                          "max": a.max, "tupleMax": tuples[tuple_package], "tuplePackage": tuple_package},
                         ensure_ascii=False))
        sys.exit(3)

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
    block = render_block(a.package, a.max, tuple_package, source_set, "gradle/" + SCRIPT_NAME)
    new_text = strip_block(build_text) + "\n" + block
    build_state = "unchanged" if new_text == build_text else "updated"
    if build_state == "updated":
        with open(build_file, "w", encoding="utf-8") as fh:
            fh.write(new_text)

    rel_out = os.path.join("build", "generated", "cartesianProduct", "kotlin", *a.package.split("."), "CartesianProduct.kt")
    print(json.dumps({
        "status": "ok",
        "script": {"path": os.path.relpath(dest, root), "state": script_state},
        "buildFile": {"path": os.path.relpath(build_file, root), "state": build_state},
        "sourceSet": source_set,
        "package": a.package,
        "max": a.max,
        "tuplePackage": tuple_package,
        "tuplesFound": tuples,
        "existingFunctions": scan_existing_functions(module_dir),
        "generatedFile": os.path.relpath(os.path.join(module_dir, rel_out), root),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
