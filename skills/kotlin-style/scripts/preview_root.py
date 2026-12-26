#!/usr/bin/env python3
"""Setup of PreviewRoot for the kotlin-style skill.

Copies the PreviewRoot kit (assets/preview-root/kotlin) into a project, and decides what to copy
from the project itself: which tier of parameter kinds its composables need, whether it is on
Material 2 or 3, whether the module is Android, which package the files get and which theme
PreviewRoot applies.

Usage:
    preview_root.py scan PATH... [--json]
    preview_root.py install (--project ROOT | --dest DIR) [--tier N] [--package PKG] [--theme FQN]
                            [--material 2|3] [--platform android|other] [--project DIR]
                            [--force] [--dry-run]

scan    Counts the parameter types of the @Composable functions under PATH (previews excluded),
        maps them to the parameter kinds of each tier, and prints the recommended tier, the
        Material version, an existing installation, the types no kind covers and the recommended
        dest (where it is installed, else `preview/` beside the one theme of the project).
install Copies core + the platform files + the Material files + tier 1..N into DEST.
        Without --dest it uses the recommended dest of `scan` of --project.
        --tier defaults to what `scan` of the project recommends. A file that already exists
        with other contents is kept unless --force (so edits of the project survive a re-run);
        re-running with a higher --tier adds the missing kinds.
Exit code: 0 when it ran, 2 on usage errors (the message says what to pass).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # also under python3 -I
from check_style import SKIP_DIRS, sanitize

SKILL_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
KIT_DIR = os.path.join(SKILL_DIR, "assets", "preview-root")
KOTLIN_DIR = os.path.join(KIT_DIR, "kotlin")
THEME_PLACEHOLDER = "AppTheme"
MAX_TIER = 3


class UsageError(Exception):
    """A problem the caller fixes by passing another argument."""


def load_manifest() -> dict:
    with open(os.path.join(KIT_DIR, "manifest.json"), encoding="utf-8") as f:
        return json.load(f)


def iter_kotlin_files(paths: list[str]):
    for path in paths:
        if os.path.isfile(path):
            if path.endswith(".kt"):
                yield path
            continue
        for root, dirs, files in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if name.endswith(".kt"):
                    yield os.path.join(root, name)


def read(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


# ---------------------------------------------------------------------------------------------
# scan
# ---------------------------------------------------------------------------------------------

FUN_DECL = re.compile(r"(?<![\w.])fun\s+(?:<[^>]*>\s*)?(?:[\w.<>?, ]+\.)?(\w+)\s*\(")
ANNOTATION_LINE = re.compile(r"^\s*@")
PREVIEW_ANNOTATION = re.compile(r"@\w*Preview\w*")
ENUM_DECL = re.compile(r"(?<![\w.])enum\s+class\s+(\w+)")
MATERIAL3_IMPORT = re.compile(r"^\s*import\s+androidx\.compose\.material3\.", re.M)
MATERIAL2_IMPORT = re.compile(r"^\s*import\s+androidx\.compose\.material\.(?!icons\.|ripple\.)", re.M)
LIST_TYPES = {"List", "ImmutableList", "PersistentList", "Set", "ImmutableSet", "Collection", "Iterable"}
OPEN, CLOSE = "([{<", ")]}>"


def match_paren(text: str, open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def split_top_level(text: str, separator: str) -> list[str]:
    """Split on `separator` outside of any bracket. `->` does not close a `<`."""
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        if ch in OPEN:
            depth += 1
        elif ch in CLOSE and not (ch == ">" and i > 0 and text[i - 1] == "-"):
            depth -= 1
        elif ch == separator and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return parts


def parameter_type(parameter: str) -> str | None:
    """`@Foo vararg name: Type = default` -> `Type`."""
    head = split_top_level(parameter, "=")[0]
    pieces = split_top_level(head, ":")
    if len(pieces) < 2:
        return None
    return re.sub(r"\s+", " ", ":".join(pieces[1:])).strip() or None


# a callback that returns Unit, by the number of its arguments: the manifest maps each to valueEvent / valueEvent2 / valueEvent3
VALUE_EVENT_KEYS = {1: "(T) -> Unit", 2: "(A, B) -> Unit", 3: "(A, B, C) -> Unit"}


@dataclass
class TypeKey:
    key: str
    nullable: bool


def classify(type_text: str, enums: set[str]) -> TypeKey:
    """The key the manifest maps to a parameter kind, or the simple type name when no kind fits."""
    text = type_text.strip()
    nullable = text.endswith("?")
    if nullable:
        text = text[:-1].strip()
        if text.startswith("(") and match_paren(text, 0) == len(text) - 1:
            text = text[1:-1].strip()
    composable = text.startswith("@Composable")
    if composable:
        text = text[len("@Composable"):].strip()
    if "->" in text:
        if composable:
            return TypeKey("@Composable () -> Unit", nullable)
        open_idx = text.find("(")
        close_idx = match_paren(text, open_idx) if open_idx >= 0 else -1
        arguments = text[open_idx + 1 : close_idx].strip() if close_idx > 0 else ""
        returns_unit = text[close_idx + 1 :].replace("->", "").strip() == "Unit"
        if returns_unit and not arguments:
            return TypeKey("() -> Unit", nullable)
        arity = len(split_top_level(arguments, ","))
        if returns_unit and arity in VALUE_EVENT_KEYS:
            return TypeKey(VALUE_EVENT_KEYS[arity], nullable)
        return TypeKey("callback", nullable)
    base = text.split("<", 1)[0].strip()
    simple = base.rsplit(".", 1)[-1]
    if simple in LIST_TYPES:
        return TypeKey("List", nullable)
    if base in ("Alignment.Horizontal", "Alignment.Vertical", "Arrangement.Horizontal", "Arrangement.Vertical"):
        return TypeKey(base, nullable)
    if simple in enums:
        return TypeKey("enum", nullable)
    return TypeKey(simple, nullable)


@dataclass
class Scan:
    files: int = 0
    composables: int = 0
    parameters: int = 0
    types: Counter = field(default_factory=Counter)
    nullable: Counter = field(default_factory=Counter)
    enum_names: Counter = field(default_factory=Counter)
    material3_imports: int = 0
    material2_imports: int = 0
    installed_dirs: list[str] = field(default_factory=list)
    theme_files: dict[str, str] = field(default_factory=dict)


def composable_headers(code: str):
    """Yield the parameter list text of every @Composable function that is not a preview."""
    lines = code.split("\n")
    line_starts = [0]
    for line in lines:
        line_starts.append(line_starts[-1] + len(line) + 1)
    for m in FUN_DECL.finditer(code):
        lineno = code.count("\n", 0, m.start())
        annotations = lines[lineno][: m.start() - line_starts[lineno]]
        above = lineno - 1
        while above >= 0 and ANNOTATION_LINE.match(lines[above]):
            annotations += "\n" + lines[above]
            above -= 1
        if "@Composable" not in annotations or PREVIEW_ANNOTATION.search(annotations):
            continue
        close = match_paren(code, m.end() - 1)
        if close < 0:
            continue
        yield code[m.end() : close]


def scan(paths: list[str]) -> Scan:
    result = Scan()
    sources = []
    enums: set[str] = set()
    for path in iter_kotlin_files(paths):
        source = read(path)
        code = "\n".join(sanitize(source))
        sources.append((path, code))
        enums.update(ENUM_DECL.findall(code))
        result.files += 1
        result.material3_imports += len(MATERIAL3_IMPORT.findall(source))
        result.material2_imports += len(MATERIAL2_IMPORT.findall(source))
        if os.path.basename(path) == "PreviewRootScope.kt":
            result.installed_dirs.append(os.path.dirname(path))
        for theme in themes_in(source):
            result.theme_files[theme] = os.path.abspath(path)
    for path, code in sources:
        # The kit itself is not what the previews of the project show
        if os.path.dirname(path) in result.installed_dirs:
            continue
        for header in composable_headers(code):
            result.composables += 1
            for parameter in split_top_level(header, ","):
                type_text = parameter_type(parameter)
                if type_text is None:
                    continue
                type_key = classify(type_text, enums)
                result.parameters += 1
                result.types[type_key.key] += 1
                if type_key.nullable:
                    result.nullable[type_key.key] += 1
                if type_key.key == "enum":
                    result.enum_names[type_text.rstrip("?").strip()] += 1
    return result


def material_of(result: Scan) -> str | None:
    if result.material3_imports == 0 and result.material2_imports == 0:
        return None
    return "3" if result.material2_imports <= result.material3_imports else "2"


def installed_tier(directory: str, manifest: dict) -> int:
    """The highest tier whose files are all in `directory`."""
    tier = 0
    for candidate in range(1, MAX_TIER + 1):
        names = os.listdir(os.path.join(KOTLIN_DIR, f"tier{candidate}"))
        if not all(os.path.isfile(os.path.join(directory, name)) for name in names):
            break
        tier = candidate
    return tier


def summarize(result: Scan, manifest: dict) -> dict:
    kind_of = {}
    for kind in manifest["kinds"]:
        for type_key in kind["types"]:
            kind_of[type_key] = kind
    tiers = {tier["tier"]: {**tier, "parameters": 0, "types": []} for tier in manifest["tiers"]}
    uncovered = []
    for type_key, count in result.types.most_common():
        kind = kind_of.get(type_key)
        if kind is None:
            uncovered.append({"type": type_key, "count": count})
            continue
        tier = tiers[kind["tier"]]
        entry = {"type": type_key, "count": count, "kind": kind["name"], "nullable": result.nullable[type_key]}
        if kind.get("everywhere"):
            # `modifier: Modifier` is on almost every composable; it says nothing about what previews need
            entry["everywhere"] = True
        else:
            tier["parameters"] += count
        tier["types"].append(entry)
    recommended = max([1] + [number for number, tier in tiers.items() if tier["parameters"] > 0])
    dest, dest_reason = recommended_dest(result.installed_dirs, result.theme_files)
    return {
        "recommended_dest": dest,
        "recommended_dest_reason": dest_reason,
        "files": result.files,
        "composables": result.composables,
        "parameters": result.parameters,
        "material": material_of(result),
        "material3_imports": result.material3_imports,
        "material2_imports": result.material2_imports,
        "installed": [
            {"dir": directory, "tier": installed_tier(directory, manifest)} for directory in result.installed_dirs
        ],
        "tiers": [tiers[number] for number in sorted(tiers)],
        "recommended_tier": recommended,
        "uncovered": uncovered,
        "enums": [name for name, _ in result.enum_names.most_common()],
    }


def print_scan(summary: dict) -> None:
    print(
        f"PreviewRoot scan: files={summary['files']} composables={summary['composables']} "
        f"parameters={summary['parameters']}"
    )
    material = summary["material"] or "unknown"
    print(
        f"material: {material} (material3 imports={summary['material3_imports']}, "
        f"material imports={summary['material2_imports']})"
    )
    if summary["installed"]:
        for installed in summary["installed"]:
            print(f"installed: {installed['dir']} (tier {installed['tier']})")
    else:
        print("installed: no")
    for tier in summary["tiers"]:
        print(f"tier {tier['tier']} {tier['title']}: {tier['parameters']} parameters - {tier['summary']}")
        for entry in tier["types"]:
            notes = []
            if entry["nullable"]:
                notes.append(f"nullable {entry['nullable']}")
            if entry.get("everywhere"):
                notes.append("not counted")
            suffix = f" ({', '.join(notes)})" if notes else ""
            print(f"  {entry['count']:>4}  {entry['type']} -> {entry['kind']}{suffix}")
    print(f"recommended tier: {summary['recommended_tier']}")
    print(f"recommended dest: {summary['recommended_dest'] or 'none'} ({summary['recommended_dest_reason']})")
    if summary["enums"]:
        print(f"enums (enumParameter): {', '.join(summary['enums'][:20])}")
    if summary["uncovered"]:
        print("no kind (choiceParameter, or add a kind):")
        for entry in summary["uncovered"][:20]:
            print(f"  {entry['count']:>4}  {entry['type']}")


# ---------------------------------------------------------------------------------------------
# install
# ---------------------------------------------------------------------------------------------

PACKAGE_DECL = re.compile(r"^\s*package\s+([\w.]+)", re.M)
SOURCE_ROOT = re.compile(r"/src/\w+/(?:kotlin|java)/")
THEME_FUN = re.compile(r"(?<![\w.])fun\s+(\w+Theme)\s*\(")
ANDROID_PLUGIN = re.compile(r"com\.android\.|\bandroid(?:Application|Library)\b|^\s*android\s*\{", re.M)
BUILD_FILES = ("build.gradle.kts", "build.gradle")
PROJECT_MARKERS = ("settings.gradle.kts", "settings.gradle", ".git")


def find_up(directory: str, names: tuple[str, ...]) -> str | None:
    current = os.path.abspath(directory)
    while True:
        for name in names:
            if os.path.exists(os.path.join(current, name)):
                return current
        parent = os.path.dirname(current)
        if parent == current:
            return None
        current = parent


def package_declared_in(directory: str) -> str | None:
    if not os.path.isdir(directory):
        return None
    for name in sorted(os.listdir(directory)):
        if name.endswith(".kt"):
            m = PACKAGE_DECL.search(read(os.path.join(directory, name)))
            if m:
                return m.group(1)
    return None


def infer_package(dest: str) -> str:
    """The package of the files next to DEST, of the nearest ancestor with sources, or of the path."""
    current, below = os.path.abspath(dest), []
    while True:
        declared = package_declared_in(current)
        if declared:
            return ".".join([declared] + below[::-1])
        parent = os.path.dirname(current)
        if parent == current or os.path.basename(current) in ("kotlin", "java", "src"):
            break
        below.append(os.path.basename(current))
        current = parent
    m = SOURCE_ROOT.search(os.path.abspath(dest).replace(os.sep, "/") + "/")
    if m:
        rest = os.path.abspath(dest).replace(os.sep, "/")[m.end() :].strip("/")
        if rest:
            return rest.replace("/", ".")
    raise UsageError(
        f"Cannot tell the package of {dest}: it has no .kt file nearby and is not under src/<set>/kotlin. "
        "Pass --package <package>."
    )


def themes_in(source: str) -> list[str]:
    """The fully qualified names of the @Composable `...Theme` functions declared in one file."""
    if "Theme" not in source:
        return []
    code = "\n".join(sanitize(source))
    package = PACKAGE_DECL.search(code)
    lines = code.split("\n")
    themes = []
    for m in THEME_FUN.finditer(code):
        lineno = code.count("\n", 0, m.start())
        annotations = "\n".join(lines[max(0, lineno - 3) : lineno + 1])
        if "@Composable" not in annotations or "private fun" in lines[lineno]:
            continue
        themes.append(f"{package.group(1)}.{m.group(1)}" if package else m.group(1))
    return themes


def find_themes(project: str) -> list[str]:
    """The fully qualified names of the @Composable `...Theme` functions of the project."""
    themes = []
    for path in iter_kotlin_files([project]):
        themes.extend(themes_in(read(path)))
    return sorted(set(themes))


def recommended_dest(installed_dirs: list[str], theme_files: dict[str, str]) -> tuple[str | None, str]:
    """Where the kit goes when --dest is not given, and why.

    The kit sits beside the theme: the module of the theme is the UI module every preview already sees,
    and `<...>/ui/theme/AppTheme.kt` gives `<...>/ui/preview/`."""
    if installed_dirs:
        return os.path.abspath(installed_dirs[0]), "already installed there"
    if len(theme_files) != 1:
        found = ", ".join(sorted(theme_files)) or "none"
        return None, f"cannot choose: themes found = {found}; pass --dest (the UI module every preview can see)"
    theme, path = next(iter(theme_files.items()))
    directory = os.path.dirname(path)
    parent = os.path.dirname(directory) if os.path.basename(directory) == "theme" else directory
    return os.path.join(parent, "preview"), f"beside the theme {theme}"


def resolve_theme(theme: str | None, project: str) -> str:
    if theme:
        return theme
    themes = find_themes(project)
    if len(themes) == 1:
        return themes[0]
    if not themes:
        raise UsageError(
            f"No @Composable fun ...Theme found under {project}. "
            "Pass --theme <fully.qualified.ThemeFunction> (e.g. androidx.compose.material3.MaterialTheme)."
        )
    raise UsageError(
        "Several themes found: " + ", ".join(themes) + ". Pass --theme <one of them> (the one the app applies)."
    )


def detect_platform(dest: str) -> str:
    """`android` when DEST is in an Android source set of a module that applies an Android plugin."""
    normalized = os.path.abspath(dest).replace(os.sep, "/") + "/"
    m = re.search(r"/src/(\w+)/", normalized)
    source_set = m.group(1) if m else "main"
    if source_set != "main" and not source_set.startswith("android") and source_set not in ("debug", "release"):
        return "other"
    module = find_up(dest, BUILD_FILES)
    if module is None:
        return "other"
    for name in BUILD_FILES:
        build_file = os.path.join(module, name)
        if os.path.isfile(build_file) and ANDROID_PLUGIN.search(read(build_file)):
            return "android"
    return "other"


def render(template: str, name: str, package: str, theme: str) -> str:
    """The file as it is written: the package line, and the theme of the project in PreviewRoot.kt."""
    body = template
    if name == "PreviewRoot.kt":
        theme_package, _, theme_name = theme.rpartition(".")
        body = re.sub(rf"(?<![\w.]){THEME_PLACEHOLDER}(?=\s*\{{)", theme_name, body)
        if theme_package and theme_package != package:
            imports = sorted(set(re.findall(r"^import .+$", body, re.M)) | {f"import {theme}"})
            first = body.index("import ")
            last_line_end = body.rindex("\nimport ")
            last_line_end = body.index("\n", last_line_end + 1)
            body = body[:first] + "\n".join(imports) + body[last_line_end:]
    return f"package {package}\n\n{body}"


def kit_files(tier: int, material: str, platform: str) -> list[str]:
    directories = ["core", platform, f"material{material}"] + [f"tier{n}" for n in range(1, tier + 1)]
    paths = []
    for directory in directories:
        root = os.path.join(KOTLIN_DIR, directory)
        paths.extend(os.path.join(root, name) for name in sorted(os.listdir(root)) if name.endswith(".kt"))
    return paths


PROJECT_OWNED = ("PreviewRoot.kt", "ProjectPreviewEnvironments.kt")


def installed_state(directory: str, manifest: dict) -> dict:
    """How the kit in `directory` compares with the bundled one: files that differ, and files that are missing.

    `PreviewRoot.kt` (it holds the theme of the project) and `ProjectPreviewEnvironments.kt`
    (the project edits it) are left out of the comparison.
    """
    tier = installed_tier(directory, manifest)
    platform = "android" if os.path.isfile(os.path.join(directory, "DarkThemeEnvironment.kt")) else "other"
    package = package_declared_in(directory) or ""
    best = None
    for material in ("3", "2"):
        differing, missing = [], []
        for source in kit_files(tier, material, platform):
            name = os.path.basename(source)
            if name in PROJECT_OWNED:
                continue
            target = os.path.join(directory, name)
            if not os.path.isfile(target):
                missing.append(name)
            elif read(target) != render(read(source), name, package, THEME_PLACEHOLDER):
                differing.append(name)
        state = {
            "dir": directory,
            "tier": tier,
            "material": material,
            "platform": platform,
            "package": package,
            "differing": differing,
            "missing": missing,
        }
        if best is None or len(differing) + len(missing) < len(best["differing"]) + len(best["missing"]):
            best = state
    return best


def install(args: argparse.Namespace) -> int:
    manifest = load_manifest()
    if args.dest:
        dest = os.path.abspath(args.dest)
        project = os.path.abspath(args.project) if args.project else (find_up(dest, PROJECT_MARKERS) or dest)
        summary = summarize(scan([project]), manifest)
    else:
        if not args.project:
            raise UsageError("Pass --dest <dir>, or --project <root> to put the kit at the recommended dest of scan.")
        project = os.path.abspath(args.project)
        summary = summarize(scan([project]), manifest)
        if summary["recommended_dest"] is None:
            raise UsageError(f"No recommended dest ({summary['recommended_dest_reason']}).")
        dest = summary["recommended_dest"]
    tier = args.tier if args.tier is not None else summary["recommended_tier"]
    material = args.material or summary["material"]
    if material is None:
        raise UsageError(
            f"No androidx.compose.material / material3 import found under {project}. "
            "The control panel needs one of them: pass --material 2 or --material 3."
        )
    platform = args.platform or detect_platform(dest)
    package = args.package or infer_package(dest)
    theme = resolve_theme(args.theme, project)
    counts: Counter = Counter()
    for source in kit_files(tier, material, platform):
        name = os.path.basename(source)
        target = os.path.join(dest, name)
        content = render(read(source), name, package, theme)
        if not os.path.exists(target):
            action = "add"
        elif read(target) == content:
            action = "same"
        elif args.force:
            action = "overwrite"
        else:
            action = "keep"
        counts[action] += 1
        if action == "keep":
            print(f"KEEP {target} (differs from the kit; pass --force to overwrite it)")
        elif action != "same":
            print(f"{action.upper()} {target}")
        if action in ("add", "overwrite") and not args.dry_run:
            os.makedirs(dest, exist_ok=True)
            with open(target, "w", encoding="utf-8") as f:
                f.write(content)
    print(
        f"OK preview-root-install: dest={dest} package={package} theme={theme} material={material} "
        f"platform={platform} tier={tier} added={counts['add']} same={counts['same']} kept={counts['keep']} "
        f"overwritten={counts['overwrite']} skipped_tiers={','.join(str(n) for n in range(tier + 1, MAX_TIER + 1)) or 'none'}"
        + (" dry-run" if args.dry_run else "")
    )
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="preview_root.py", description="Setup of PreviewRoot.")
    commands = parser.add_subparsers(dest="command", required=True)
    scan_parser = commands.add_parser("scan", help="recommend a tier from the composables of the project")
    scan_parser.add_argument("paths", nargs="+")
    scan_parser.add_argument("--json", action="store_true")
    install_parser = commands.add_parser("install", help="copy the kit into the project")
    install_parser.add_argument("--dest", help="default: the recommended dest of scan (needs --project)")
    install_parser.add_argument("--tier", type=int, choices=range(1, MAX_TIER + 1))
    install_parser.add_argument("--package")
    install_parser.add_argument("--theme")
    install_parser.add_argument("--material", choices=("2", "3"))
    install_parser.add_argument("--platform", choices=("android", "other"))
    install_parser.add_argument("--project")
    install_parser.add_argument("--force", action="store_true")
    install_parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "install":
            return install(args)
        missing = [path for path in args.paths if not os.path.exists(path)]
        if missing:
            raise UsageError("No such path: " + ", ".join(missing))
        summary = summarize(scan(args.paths), load_manifest())
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print_scan(summary)
        print(
            f"OK preview-root-scan: files={summary['files']} composables={summary['composables']} "
            f"recommended_tier={summary['recommended_tier']} material={summary['material'] or 'unknown'} "
            f"uncovered={len(summary['uncovered'])} dest={summary['recommended_dest'] or 'none'}"
        )
        return 0
    except UsageError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
