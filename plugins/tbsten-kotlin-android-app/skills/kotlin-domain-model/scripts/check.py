#!/usr/bin/env python3
"""Checks the :domain:model / :domain:model:testing conventions that a script can decide.

Findings (one per line: "<severity> <id> <path>:<line> <message>"):
  error   missing-samples        a model in --model has no {Model}Samples object in --testing
  error   samples-not-arb-factory {Model}Samples does not implement ArbFactory
  error   samples-without-basic   {Model}Samples (not an enum) has no `val basic by representative`
  warning arb-missing-parameter  a hand-written arbFactory() does not set a constructor parameter (it keeps its default forever)
  error   forbidden-import       a file in --model imports a platform / framework library (android, ktor, DI, DB ...)
  error   model-project-dependency the :domain:model build file depends on another project module

The last line is "OK kotlin-domain-model-check findings=<n> errors=<n>". Exit 1 when there is an error, 0 otherwise.
Standard library only. Run it as-is; do not edit or reimplement it.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kt  # noqa: E402

FORBIDDEN_IMPORTS = [
    "android.", "androidx.", "io.ktor.", "retrofit2.", "okhttp3.", "dagger.", "javax.inject.", "jakarta.inject.",
    "org.koin.", "me.tatarka.inject.", "dev.zacsweers.metro.", "com.google.firebase.", "app.cash.sqldelight.",
    "io.realm.", "org.jetbrains.exposed.",
]
SAMPLED_KINDS = ("data class", "value class", "enum class", "sealed class", "sealed interface", "class")
SAMPLES_RE = re.compile(r"^(?:(?:public|internal)\s+)?(?:data\s+)?object\s+(\w+)Samples\b([^{]*)\{", re.M)


def module_dir(source_dir):
    parts = source_dir.replace("\\", "/").split("/")
    if "src" in parts:
        return "/".join(parts[:parts.index("src")]) or "."
    return source_dir


def main():
    p = argparse.ArgumentParser(description="Check the kotlin-domain-model conventions.")
    p.add_argument("--project", required=True, help="project root")
    p.add_argument("--model", required=True, help="source dir of :domain:model (relative to --project)")
    p.add_argument("--testing", required=True, help="source dir of :domain:model:testing (a <dir>:<package> value is accepted too)")
    a = p.parse_args()

    project = os.path.abspath(a.project)
    model_root = os.path.join(project, a.model)
    testing_root = os.path.join(project, a.testing.split(":")[0])
    for path, flag in ((model_root, "--model"), (testing_root, "--testing")):
        if not os.path.isdir(path):
            print("ERROR check: %s が存在しない: %s" % (flag, os.path.relpath(path, project)), file=sys.stderr)
            print("FIX: setup で決めた source set のディレクトリ (.claude/rules/kotlin-domain-model.md の配置先の表) を渡す", file=sys.stderr)
            sys.exit(1)

    findings = []

    def add(severity, rule, path, line, message):
        findings.append((severity, rule, "%s:%d" % (os.path.relpath(path, project), line), message))

    models = {}
    for path in kt.walk_kt(model_root, include_tests=False):
        text = kt.read(path)
        for n, line in enumerate(text.split("\n"), 1):
            m = re.match(r"^import\s+([\w.]+)", line)
            if m and any(m.group(1).startswith(prefix) for prefix in FORBIDDEN_IMPORTS):
                add("error", "forbidden-import", path, n,
                    "%s を import している。:domain:model は platform・framework に依存しない (DTO・Entity は data のモジュールに置く)" % m.group(1))
        for t in kt.top_level_types(text):
            if t["kind"] in SAMPLED_KINDS and not (t["kind"] == "class" and not t["params"]):
                models[t["name"]] = (t, path)

    module = os.path.join(project, module_dir(a.model))
    for build in ("build.gradle.kts", "build.gradle"):
        build_path = os.path.join(module, build)
        if not os.path.exists(build_path):
            continue
        for n, line in enumerate(kt.read(build_path).split("\n"), 1):
            code = line.split("//")[0]
            if re.search(r"\bproject\s*\(|\bprojects\.", code):
                add("error", "model-project-dependency", build_path, n,
                    ":domain:model が他のプロジェクトモジュールに依存している。依存の向きを逆にするか、依存先の型を :domain:model に移す")

    samples = {}
    for path in kt.walk_kt(testing_root, include_tests=False):
        text = kt.read(path)
        clean = kt.strip_comments(text)
        for m in SAMPLES_RE.finditer(clean):
            body_start = m.end() - 1
            body = text[body_start:kt.balanced(clean, body_start, "{", "}")]
            head = text[:m.start()].rsplit("\n\n", 1)[-1] + m.group(0)
            samples[m.group(1)] = {
                "path": path,
                "line": clean.count("\n", 0, m.start()) + 1,
                "supertypes": m.group(2),
                "body": body,
                "ksp": "@GenerateArb" in head,
            }

    for name, (t, path) in sorted(models.items()):
        s = samples.get(name)
        if s is None:
            add("error", "missing-samples", path, t["line"],
                "%s の %sSamples が無い。add-model モードの scaffold_samples.py --type %s で作る" % (name, name, name))
            continue
        if "ArbFactory" not in s["supertypes"]:
            add("error", "samples-not-arb-factory", s["path"], s["line"], "%sSamples が ArbFactory<%s> を実装していない" % (name, name))
        if t["kind"] != "enum class" and not re.search(r"\bval\s+basic\s+by\s+representative\b", s["body"]):
            add("error", "samples-without-basic", s["path"], s["line"], "%sSamples に `val basic by representative { ... }` が無い" % name)
        if s["ksp"] or t["kind"] not in ("data class", "value class", "class"):
            continue
        m = re.search(r"fun\s+arbFactory\s*\(\s*\)", s["body"])
        if not m:
            continue
        arb_body = s["body"][m.end():]
        missing = [prm["name"] for prm in t["params"] if not re.search(r"\b%s\s*=" % re.escape(prm["name"]), arb_body)]
        if missing:
            add("warning", "arb-missing-parameter", s["path"], s["line"],
                "%sSamples.arbFactory() が %s を Arb から作っていない (既定値のまま固定される)" % (name, ", ".join(missing)))

    for f in findings:
        print("%s %s %s %s" % f)
    errors = sum(1 for f in findings if f[0] == "error")
    print("OK kotlin-domain-model-check findings=%d errors=%d" % (len(findings), errors))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
