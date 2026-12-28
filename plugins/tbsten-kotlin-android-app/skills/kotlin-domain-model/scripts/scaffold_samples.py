#!/usr/bin/env python3
"""Writes the {Model}Samples skeleton of domain models that have none yet.

For every top-level data class / value class / enum class in the :domain:model source dir (or only --type ones),
writes <testing dir>/<package path>/{Model}Samples.kt with:
  - `val basic by representative { ... }` filled with placeholder values (enum: one representative per entry)
  - `override fun arbFactory()` building every constructor parameter from an Arb
    When GenerateArb.kt (placed by setup.py --ksp) is in the testing package, the object gets `@GenerateArb(Model::class)`
    instead and `arbFactory()` calls the generated `modelArb()`
Values the script cannot decide are left as `TODO("...")` (it still compiles) and listed in "todos".
sealed / other types are not written; they are listed in "manual" for the AI to write by hand.
Existing {Model}Samples files are never touched (listed as "exists").

The last line of stdout is a single-line JSON result. Exit codes: 0 ok / 1 invalid arguments (see FIX: on stderr).
Standard library only. Run it as-is; do not edit or reimplement it.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kt  # noqa: E402

PACKAGE_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)*$")
# qualified type -> (basic value, kotest Arb function). Keep in step with Builtins in assets/ksp (the KSP processor).
# A basic value that names the type needs an import of the type; the script adds it.
BUILTINS = {
    "kotlin.String": ('"sample"', "string"),
    "kotlin.Int": ("1", "int"),
    "kotlin.Long": ("1L", "long"),
    "kotlin.Short": ("1", "short"),
    "kotlin.Byte": ("1", "byte"),
    "kotlin.Double": ("1.0", "double"),
    "kotlin.Float": ("1f", "float"),
    "kotlin.Boolean": ("false", "boolean"),
    "kotlin.Char": ("'a'", "char"),
    "kotlin.UInt": ("1u", "uInt"),
    "kotlin.ULong": ("1uL", "uLong"),
    "kotlin.UShort": ("1u.toUShort()", "uShort"),
    "kotlin.UByte": ("1u.toUByte()", "uByte"),
    "kotlin.time.Duration": ('Duration.parse("1h")', "duration"),
    "kotlin.time.Instant": ('Instant.parse("2026-01-01T00:00:00Z")', "kotlinInstant"),
    "java.time.Instant": ('Instant.parse("2026-01-01T00:00:00Z")', "javaInstant"),
    "java.time.LocalDate": ('LocalDate.parse("2026-01-01")', "localDate"),
    "java.time.LocalDateTime": ('LocalDateTime.parse("2026-01-01T00:00:00")', "localDateTime"),
    "java.time.LocalTime": ('LocalTime.parse("09:00")', "localTime"),
    "java.time.OffsetDateTime": ('OffsetDateTime.parse("2026-01-01T00:00:00Z")', "offsetDateTime"),
    "java.time.ZonedDateTime": ('ZonedDateTime.parse("2026-01-01T00:00:00Z")', "zonedDateTime"),
    "java.time.Period": ("Period.ofDays(1)", "period"),
    "java.time.Year": ("Year.of(2026)", "year"),
    "java.time.YearMonth": ('YearMonth.parse("2026-01")', "yearMonth"),
    "java.util.UUID": ('UUID.fromString("00000000-0000-0000-0000-000000000001")', "uuid"),
    "java.math.BigDecimal": ('BigDecimal("1")', "bigDecimal"),
}
IMPLICIT = {q.split(".")[-1]: q for q in BUILTINS if q.count(".") == 1}
COLLECTIONS = {
    "List": ("listOf", "list"),
    "Set": ("setOf", "set"),
}
SAMPLED_KINDS = ("data class", "value class", "enum class", "class")


def fail(what, fix):
    print("ERROR scaffold: " + what, file=sys.stderr)
    print("FIX: " + fix, file=sys.stderr)
    sys.exit(1)


class Gen:
    """Builds the basic value and the Arb expression of one type, collecting imports and TODOs."""

    def __init__(self, models, self_name, file_imports):
        self.models = models
        self.file_imports = file_imports
        self.self_name = self_name
        self.imports = set()
        self.basic_imports = set()
        self.todos = []

    def builtin(self, base_written):
        """The qualified name of a BUILTINS type written as base_written in the model file, or None."""
        if base_written in BUILTINS:
            return base_written
        simple = base_written.split(".")[-1]
        for imp in self.file_imports:
            if imp.endswith("." + simple) and imp in BUILTINS:
                return imp
        if simple in IMPLICIT and "." not in base_written:
            return IMPLICIT[simple]
        return None

    def refers_self(self, t):
        return re.search(r"\b%s\b" % re.escape(self.self_name), t) is not None

    def basic(self, t):
        t = t.strip()
        if self.refers_self(t):
            base, args = split_generic(t.rstrip("?"))
            if t.endswith("?"):
                return "null"
            if base in COLLECTIONS:
                return "empty%s()" % base
            if base == "Map":
                return "emptyMap()"
            self.todos.append("%s の代表値 (自分自身を含む型)" % t)
            return 'TODO("%s の代表値")' % t
        if t.endswith("?"):
            inner = t[:-1]
            return "null" if self.required(inner) else self.basic(inner)
        base, args = split_generic(t)
        q = self.builtin(base)
        if q:
            value = BUILTINS[q][0]
            simple = q.split(".")[-1]
            if value.startswith(simple + ".") or value.startswith(simple + "("):
                # resolved in render(): imported, or written fully qualified when two types share the simple name
                self.basic_imports.add(q)
                return "\x00%s\x00%s" % (q, value[len(simple):])
            return value
        if base in COLLECTIONS and len(args) == 1:
            return "%s(%s)" % (COLLECTIONS[base][0], self.basic(args[0]))
        if base == "Map" and len(args) == 2:
            return "mapOf(%s to %s)" % (self.basic(args[0]), self.basic(args[1]))
        if base in self.models:
            entries = self.models[base]["enum_entries"]
            return "%sSamples.%s" % (base, enum_property(entries[0]) if entries else "basic")
        self.todos.append("%s の代表値" % t)
        return 'TODO("%s の代表値")' % t

    def required(self, t):
        """True when the KSP processor leaves this parameter without a default."""
        if self.refers_self(t):
            return True
        base, args = split_generic(t.strip().rstrip("?"))
        if self.builtin(base) or base in self.models:
            return False
        if (base in COLLECTIONS and len(args) == 1) or (base == "Map" and len(args) == 2):
            return any(self.required(x) for x in args)
        return True

    def arb(self, t):
        t = t.strip()
        if self.refers_self(t):
            self.todos.append("%s の Arb (自分自身を含む型。深さを抑えて組み立てる)" % t)
            return 'TODO("%s の Arb")' % t
        if t.endswith("?"):
            if self.required(t[:-1]):
                self.todos.append("%s の Arb" % t)
                return 'TODO("%s の Arb")' % t
            self.imports.add("io.kotest.property.arbitrary.orNull")
            return "%s.orNull()" % self.arb(t[:-1])
        base, args = split_generic(t)
        q = self.builtin(base)
        if q:
            self.imports.add("io.kotest.property.arbitrary." + BUILTINS[q][1])
            return "Arb.%s()" % BUILTINS[q][1]
        if base in COLLECTIONS and len(args) == 1:
            self.imports.add("io.kotest.property.arbitrary." + COLLECTIONS[base][1])
            return "Arb.%s(%s)" % (COLLECTIONS[base][1], self.arb(args[0]))
        if base == "Map" and len(args) == 2:
            self.imports.add("io.kotest.property.arbitrary.map")
            return "Arb.map(%s, %s)" % (self.arb(args[0]), self.arb(args[1]))
        if base in self.models:
            return "%sSamples.arb()" % base
        self.todos.append("%s の Arb" % t)
        return 'TODO("%s の Arb")' % t


def enum_property(entry):
    prop = entry.lower() if entry.isupper() else entry[0].lower() + entry[1:]
    return re.sub(r"_(\w)", lambda m: m.group(1).upper(), prop)


def split_generic(t):
    m = re.match(r"^([\w.]+)\s*(?:<(.*)>)?$", t.strip())
    if not m:
        return t, []
    base = m.group(1)
    simple = base.split(".")[-1]
    # keep a fully qualified builtin (java.time.Instant) as written; otherwise use the simple name (ItemStatus.OnSale -> OnSale)
    if base not in BUILTINS:
        base = simple
    args = kt.split_top(m.group(2)) if m.group(2) else []
    return base, [a.strip() for a in args]


def render(model, model_package, package, models, ksp, file_imports):
    gen = Gen(models, model["name"], file_imports)
    name = model["name"]
    imports = {
        "io.kotest.property.Arb",
    }
    if model_package and model_package != package:
        imports.add("%s.%s" % (model_package, name))
    lines = []
    if model["kind"] == "enum class":
        imports.add("io.kotest.property.arbitrary.enum")
        reps = []
        for entry in model["enum_entries"]:
            reps.append("    val %s by representative { %s.%s }" % (enum_property(entry), name, entry))
        body = "\n".join(reps)
        if ksp:
            imports.discard("io.kotest.property.arbitrary.enum")
            arb = "    override fun arbFactory(): Arb<%s> = %sArb()" % (name, name[0].lower() + name[1:])
        else:
            arb = "    override fun arbFactory(): Arb<%s> = Arb.enum<%s>()" % (name, name)
    else:
        params = model["params"]
        basic_args = ["            %s = %s," % (p["name"], gen.basic(p["type"])) for p in params]
        arb_args = ["            %s = %s.bind()," % (p["name"], gen.arb(p["type"])) for p in params]
        if params:
            basic = "    val basic by representative {\n        %s(\n%s\n        )\n    }" % (name, "\n".join(basic_args))
            arb_body = "        %s(\n%s\n        )" % (name, "\n".join(arb_args))
        else:
            basic = "    val basic by representative { %s() }" % name
            arb_body = "        %s()" % name
        body = "    // TODO: basic を業務上ありがちな値に直し、境界・特徴のある代表値を basic.copy(...) で足す\n" + basic
        if ksp:
            fn = name[0].lower() + name[1:] + "Arb"
            required = [p for p in params if gen.required(p["type"])]
            gen.imports.clear()
            gen.todos = [t for t in gen.todos if " の Arb" not in t]
            if required:
                args = "\n".join('            %s = TODO("%s の Arb"),' % (p["name"], p["type"]) for p in required)
                gen.todos += ["%s の Arb (KSP が既定値を作れない引数)" % p["type"] for p in required]
                arb = "    override fun arbFactory(): Arb<%s> =\n        %s(\n%s\n        )" % (name, fn, args)
            else:
                arb = "    override fun arbFactory(): Arb<%s> = %s()" % (name, fn)
        elif model["kind"] == "value class" and len(params) == 1:
            imports.add("io.kotest.property.arbitrary.map")
            arb = "    override fun arbFactory(): Arb<%s> = %s.map(::%s)" % (name, gen.arb(params[0]["type"]), name)
        else:
            imports.add("io.kotest.property.arbitrary.arbitrary")
            arb = "    override fun arbFactory(): Arb<%s> = arbitrary {\n%s\n    }" % (name, arb_body)
    simple_names = {}
    for q in gen.basic_imports:
        simple_names.setdefault(q.split(".")[-1], set()).add(q)

    def resolve(m):
        q = m.group(1)
        return q if len(simple_names[q.split(".")[-1]]) > 1 else q.split(".")[-1]
    body = re.sub(r"\x00([\w.]+)\x00", resolve, body)
    for imp in gen.imports:
        imports.add(imp)
    for q in gen.basic_imports:
        if len(simple_names[q.split(".")[-1]]) == 1:
            imports.add(q)
    annotation = "@GenerateArb(%s::class)\n" % name if ksp else ""
    text = "package %s\n\n%s\n\n/** The representative values and the generator of [%s]. */\n%sobject %sSamples : Samples<%s>(), ArbFactory<%s> {\n%s\n\n%s\n}\n" % (
        package,
        "\n".join("import " + i for i in sorted(imports)),
        name, annotation, name, name, name, body, arb,
    )
    return text, gen.todos


def main():
    p = argparse.ArgumentParser(description="Write the {Model}Samples skeleton of domain models.")
    p.add_argument("--project", required=True, help="project root")
    p.add_argument("--model", required=True, help="source dir of :domain:model (relative to --project)")
    p.add_argument("--testing", required=True, help="<source dir>:<package> of :domain:model:testing (same value as setup.py)")
    p.add_argument("--type", action="append", default=[], help="only this model (simple name, repeatable)")
    p.add_argument("--dry-run", action="store_true", help="print the plan without writing")
    a = p.parse_args()

    project = os.path.abspath(a.project)
    model_root = os.path.join(project, a.model)
    if not os.path.isdir(model_root):
        fail("--model が存在しない: " + a.model, ":domain:model の source set のディレクトリ (例: domain/model/src/main/kotlin) を渡す")
    m = re.match(r"^(.+):([^:]+)$", a.testing)
    if not m or not PACKAGE_RE.match(m.group(2)):
        fail("--testing の形式が不正: " + a.testing, "setup.py に渡したのと同じ <source dir>:<package> を渡す")
    testing_dir, package = m.groups()
    out_dir = os.path.join(project, testing_dir, *package.split("."))
    marker = os.path.join(out_dir, "GenerateArb.kt")
    ksp = os.path.exists(marker) and "annotation class GenerateArb" in kt.read(marker)

    models = {}
    found = []
    for path in kt.walk_kt(model_root):
        text = kt.read(path)
        pkg = kt.package_of(text)
        for t in kt.top_level_types(text):
            if t["kind"] in ("fun interface", "annotation class", "interface"):
                continue
            models[t["name"]] = {"package": pkg, "kind": t["kind"], "enum_entries": t["enum_entries"]}
            found.append((t, pkg, path, kt.imports_of(text)))
    unknown = [t for t in a.type if t not in models]
    if unknown:
        fail("--type の型が :domain:model に無い: " + ", ".join(unknown), "型の simple name を渡す。先に model を :domain:model に置く")

    written, exists, manual, todos = [], [], [], []
    for t, pkg, path, file_imports in found:
        if a.type and t["name"] not in a.type:
            continue
        dest = os.path.join(out_dir, t["name"] + "Samples.kt")
        rel = os.path.relpath(dest, project)
        if os.path.exists(dest):
            exists.append(rel)
            continue
        if t["kind"] not in SAMPLED_KINDS or (t["kind"] == "class" and not t["params"]):
            manual.append({"type": t["name"], "kind": t["kind"], "path": os.path.relpath(path, project)})
            continue
        text, type_todos = render(t, pkg, package, models, ksp, file_imports)
        todos += ["%s: %s" % (rel, x) for x in type_todos]
        written.append(rel)
        print("%s %s" % ("PLAN" if a.dry_run else "CREATE", rel))
        if not a.dry_run:
            os.makedirs(out_dir, exist_ok=True)
            with open(dest, "w", encoding="utf-8") as f:
                f.write(text)

    print(json.dumps({
        "status": "DRY_RUN" if a.dry_run else "OK",
        "ksp": ksp,
        "written": written,
        "exists": exists,
        "manual": manual,
        "todos": todos,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
