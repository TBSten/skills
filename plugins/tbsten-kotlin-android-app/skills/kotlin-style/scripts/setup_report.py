#!/usr/bin/env python3
"""Setup report for the kotlin-style skill.

Tells which of the things the style expects every project to have are missing in a project,
and writes an HTML report where the user picks what to add and copies a prompt for the AI.
What is checked is listed in assets/setup/items.json; each item has a detector in this file.

Usage:
    setup_report.py report PROJECT [--out FILE] [--json]
    setup_report.py dismiss PROJECT ID...
    setup_report.py restore PROJECT ID...
    setup_report.py notice PROJECT
    setup_report.py apply PROJECT ID

report  writes the HTML report (default: PROJECT/build/kotlin-style/setup-report.html) and remembers
        in PROJECT/.claude/kotlin-style-setup.json that this version of the skill was reported.
dismiss records items the user does not want, so they are no longer counted as missing. restore undoes it.
notice  prints one `SETUP ...` line when a report is due: the project was never reported, or the skill
        changed since the last report, and something is missing. Prints nothing otherwise. Read-only.

apply   adds an item that needs no decision (ktlint-editorconfig: the absent settings of .editorconfig).
        Running it again changes nothing. The other items are added by following their `how` file.

States of an item: missing (not there), partial (there, but not all of it), update (differs from what the
skill bundles now), ok, na (does not apply to this project).
Exit code: 0 when the command ran, 2 on usage errors.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

import check_style
import preview_root
from check_style import SKIP_DIRS

SKILL_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SETUP_DIR = os.path.join(SKILL_DIR, "assets", "setup")
STATE_FILE = os.path.join(".claude", "kotlin-style-setup.json")
DEFAULT_OUT = os.path.join("build", "kotlin-style", "setup-report.html")
DUE_STATES = ("missing", "partial", "update")
STATE_LABELS = {
    "missing": "足りない",
    "partial": "一部だけ",
    "update": "更新あり",
    "ok": "入っている",
    "na": "対象外",
}
MAX_EVIDENCE = 5
EDITORCONFIG_SECTION = re.compile(r"^\s*\[(.+)\]\s*$")
EDITORCONFIG_PAIR = re.compile(r"^\s*([\w.]+)\s*=\s*(\S+)\s*$")


class UsageError(Exception):
    """A problem the caller fixes by passing another argument."""


def read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return ""


def load_items() -> list[dict]:
    with open(os.path.join(SETUP_DIR, "items.json"), encoding="utf-8") as f:
        return json.load(f)["items"]


def setup_version() -> str:
    """Changes whenever what the report checks or installs changes: the items and the bundled kit."""
    digest = hashlib.sha256()
    for root in (SETUP_DIR, preview_root.KIT_DIR):
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames.sort()
            for name in sorted(filenames):
                path = os.path.join(dirpath, name)
                digest.update(os.path.relpath(path, SKILL_DIR).encode())
                with open(path, "rb") as f:
                    digest.update(f.read())
    return digest.hexdigest()[:12]


# ---------------------------------------------------------------------------------------------
# what the project looks like


def is_build_logic(path: str) -> bool:
    lowered = path.replace(os.sep, "/").lower()
    return any(key in lowered for key in ("/build-logic", "/buildlogic", "/buildsrc", "/convention"))


def build_files(project: str) -> list[str]:
    """Gradle build files, version catalogs, and the sources of build-logic / buildSrc."""
    found = []
    for dirpath, dirnames, filenames in os.walk(project):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and (d != "src" or is_build_logic(dirpath)))
        for name in sorted(filenames):
            if name.endswith((".gradle.kts", ".gradle", ".versions.toml")) or (
                name.endswith((".kt", ".kts")) and is_build_logic(dirpath)
            ):
                found.append(os.path.join(dirpath, name))
    return found


def relative(path: str, project: str) -> str:
    return os.path.relpath(path, project).replace(os.sep, "/")


def item_result(state: str, detail: list[str], **extra) -> dict:
    return {"state": state, "detail": detail, **extra}


# ---------------------------------------------------------------------------------------------
# detectors


def detect_preview_root(project: str, builds: list[str]) -> dict:
    manifest = preview_root.load_manifest()
    summary = preview_root.summarize(preview_root.scan([project]), manifest)
    if summary["composables"] == 0 and not summary["installed"]:
        return item_result("na", ["@Composable の関数が見つからない"])
    recommended = summary["recommended_tier"]
    counts = [
        f"tier {tier['tier']} ({tier['title']}): 渡せる引数が {tier['parameters']} 個"
        for tier in summary["tiers"]
        if 0 < tier["tier"]
    ]
    choices = [
        {
            "value": str(tier["tier"]),
            "label": f"tier {tier['tier']} まで ({tier['title']})",
        }
        for tier in summary["tiers"]
        if 0 < tier["tier"]
    ]
    option = {"name": "tier", "label": "入れる範囲", "choices": choices, "default": str(recommended)}
    if not summary["installed"]:
        detail = [f"Composable {summary['composables']} 個の引数を数えた。おすすめは tier {recommended}"] + counts
        return item_result("missing", detail, option=option)
    installed = preview_root.installed_state(summary["installed"][0]["dir"], manifest)
    where = f"{relative(installed['dir'], project)} に tier {installed['tier']} まで入っている"
    if installed["tier"] < recommended:
        detail = [f"{where}。おすすめは tier {recommended}"] + counts
        return item_result("partial", detail, option=option)
    changed = installed["differing"] + installed["missing"]
    if changed:
        names = ", ".join(changed[:MAX_EVIDENCE]) + (" など" if MAX_EVIDENCE < len(changed) else "")
        detail = [
            where,
            f"同梱の一式と違うファイルが {len(installed['differing'])} 個、無いファイルが {len(installed['missing'])} 個: {names}",
            "skill の更新か、プロジェクトでの編集のどちらか。取り込む前に差分を確かめる",
        ]
        return item_result("update", detail)
    return item_result("ok", [where])


def detect_all_warnings_as_errors(project: str, builds: list[str]) -> dict:
    gradle = [path for path in builds if not path.endswith(".toml")]
    if not gradle:
        return item_result("na", ["Gradle の build ファイルが見つからない"])
    for path in gradle:
        if check_style.WARNINGS_AS_ERRORS.search(read(path)):
            return item_result("ok", [f"{relative(path, project)} で有効になっている"])
    return item_result("missing", ["どの build ファイルにも allWarningsAsErrors = true が無い"])


def editorconfig_expected() -> list[tuple[str, list[tuple[str, str]]]]:
    """The settings the rule asks for, by section. Read from the rule, so they are written in one place."""
    rule = read(os.path.join(SKILL_DIR, "references", "rules", "ktlint-editorconfig.md"))
    block = re.search(r"```editorconfig\n(.*?)```", rule, re.S)
    if block is None:
        raise UsageError("references/rules/ktlint-editorconfig.md has no ```editorconfig block.")
    sections: list[tuple[str, list[tuple[str, str]]]] = []
    for line in block.group(1).splitlines():
        header = EDITORCONFIG_SECTION.match(line)
        pair = EDITORCONFIG_PAIR.match(line)
        if header:
            sections.append((header.group(1), []))
        elif pair and sections:
            sections[-1][1].append((pair.group(1), pair.group(2)))
    return sections


def editorconfig_absent(project: str) -> list[tuple[str, str, str]]:
    """(section, key, value) of the expected settings whose key is nowhere in the .editorconfig of the project.

    A key that is there with another value is the project's decision, so it is not counted.
    """
    present = {m.group(1) for m in map(EDITORCONFIG_PAIR.match, read(os.path.join(project, ".editorconfig")).splitlines()) if m}
    return [
        (section, key, value)
        for section, pairs in editorconfig_expected()
        for key, value in pairs
        if key not in present
    ]


def detect_ktlint_editorconfig(project: str, builds: list[str]) -> dict:
    total = sum(len(pairs) for _, pairs in editorconfig_expected())
    absent = editorconfig_absent(project)
    if not os.path.isfile(os.path.join(project, ".editorconfig")):
        return item_result("missing", [f".editorconfig が無い (設定 {total} 個)"])
    if absent:
        lines = [f"[{section}] {key} = {value}" for section, key, value in absent]
        return item_result("partial", [f".editorconfig に無い設定が {len(absent)} 個"] + lines)
    return item_result("ok", [f".editorconfig に設定 {total} 個がそろっている"])


def apply_ktlint_editorconfig(project: str) -> int:
    """Adds the absent settings: into the section when the file has it, else as a new section at the end."""
    path = os.path.join(project, ".editorconfig")
    lines = read(path).splitlines()
    absent = editorconfig_absent(project)
    for section in dict.fromkeys(section for section, _, _ in absent):
        additions = [f"{key} = {value}" for s, key, value in absent if s == section]
        headers = [i for i, line in enumerate(lines) if (m := EDITORCONFIG_SECTION.match(line)) and m.group(1) == section]
        if headers:
            end = next((i for i in range(headers[0] + 1, len(lines)) if EDITORCONFIG_SECTION.match(lines[i])), len(lines))
            while headers[0] + 1 < end and lines[end - 1].strip() == "":
                end -= 1
            lines[end:end] = additions
        else:
            if lines and lines[-1].strip() != "":
                lines.append("")
            lines.extend([f"[{section}]"] + additions)
        for addition in additions:
            print(f"ADD [{section}] {addition}")
    if absent:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return len(absent)


def android_config_pattern() -> re.Pattern:
    for rule, pattern, _ in check_style.RULES_ON_CODE:
        if rule == "android-config-object":
            return pattern
    raise UsageError("check_style.py has no android-config-object rule.")


def detect_android_config_object(project: str, builds: list[str]) -> dict:
    gradle = [path for path in builds if not path.endswith(".toml")]
    if not any(preview_root.ANDROID_PLUGIN.search(read(path)) for path in gradle):
        return item_result("na", ["Android の module が見つからない"])
    pattern = android_config_pattern()
    hits = []
    for path in gradle:
        for number, line in enumerate(check_style.sanitize(read(path)), start=1):
            if pattern.search(line) and not check_style.CONFIG_DECL.match(line):
                hits.append(f"{relative(path, project)}:{number}: {line.strip()}")
    if hits:
        more = [f"ほか {len(hits) - MAX_EVIDENCE} 行"] if MAX_EVIDENCE < len(hits) else []
        return item_result("missing", [f"build ファイルに直接書かれた版が {len(hits)} 行"] + hits[:MAX_EVIDENCE] + more)
    return item_result("ok", ["build ファイルに直接書かれた SDK・JVM の版は無い"])


def detect_kotest(project: str, builds: list[str]) -> dict:
    if not builds:
        return item_result("na", ["Gradle の build ファイルが見つからない"])
    for path in builds:
        if "io.kotest" in read(path):
            return item_result("ok", [f"{relative(path, project)} に kotest の依存がある"])
    junit = sum(
        1
        for path in preview_root.iter_kotlin_files([project])
        if check_style.TEST_PATH.search(path.replace(os.sep, "/")) and "org.junit" in read(path)
    )
    detail = ["build ファイルと version catalog に io.kotest の依存が無い"]
    if junit:
        detail.append(f"JUnit で書かれたテストが {junit} ファイルある。既存のテストの書き換えは別の作業になる")
    return item_result("missing", detail)


DETECTORS = {
    "preview-root": detect_preview_root,
    "all-warnings-as-errors": detect_all_warnings_as_errors,
    "ktlint-editorconfig": detect_ktlint_editorconfig,
    "android-config-object": detect_android_config_object,
    "kotest": detect_kotest,
}


# ---------------------------------------------------------------------------------------------
# state of the project


def load_state(project: str) -> dict:
    text = read(os.path.join(project, STATE_FILE))
    if not text:
        return {"seen": None, "dismissed": []}
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise UsageError(f"{os.path.join(project, STATE_FILE)} is not valid JSON ({e}). Fix or delete it.") from e
    return {"seen": data.get("seen"), "dismissed": list(data.get("dismissed", []))}


def save_state(project: str, state: dict) -> None:
    path = os.path.join(project, STATE_FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"seen": state["seen"], "dismissed": sorted(set(state["dismissed"]))}, f, ensure_ascii=False, indent=2)
        f.write("\n")


def collect(project: str, state: dict) -> dict:
    builds = build_files(project)
    items = []
    for item in load_items():
        detector = DETECTORS.get(item["id"])
        if detector is None:
            raise UsageError(f"assets/setup/items.json lists '{item['id']}', but setup_report.py has no detector for it.")
        result = detector(project, builds)
        items.append(
            {
                **item,
                **result,
                "stateLabel": STATE_LABELS[result["state"]],
                "dismissed": item["id"] in state["dismissed"],
            }
        )
    return {"project": project, "version": setup_version(), "items": items}


def due(data: dict) -> list[dict]:
    return [item for item in data["items"] if item["state"] in DUE_STATES and not item["dismissed"]]


def summary_line(name: str, data: dict, extra: str = "") -> str:
    waiting = due(data)
    ok = sum(1 for item in data["items"] if item["state"] == "ok")
    dismissed = sum(1 for item in data["items"] if item["dismissed"])
    ids = ",".join(item["id"] for item in waiting) or "-"
    return f"{name}: due={len(waiting)} ({ids}) ok={ok} dismissed={dismissed}{extra}"


# ---------------------------------------------------------------------------------------------
# commands


def render_html(data: dict) -> str:
    template = read(os.path.join(SETUP_DIR, "report.html"))
    if "__DATA__" not in template:
        raise UsageError("assets/setup/report.html has no __DATA__ placeholder.")
    # `</` would end the <script> element early
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return template.replace("__DATA__", payload)


def print_items(data: dict) -> None:
    for item in data["items"]:
        mark = " (dismissed)" if item["dismissed"] else ""
        print(f"{item['state']:<8}{item['id']}{mark} - {item['title']}")
        for line in item["detail"]:
            print(f"          {line}")


def command_report(args: argparse.Namespace) -> int:
    project = resolve_project(args.project)
    state = load_state(project)
    data = collect(project, state)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    out = os.path.abspath(args.out) if args.out else os.path.join(project, DEFAULT_OUT)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render_html(data))
    state["seen"] = data["version"]
    save_state(project, state)
    print_items(data)
    print(summary_line("OK setup-report", data, extra=f" out={out}"))
    return 0


def command_dismiss(args: argparse.Namespace, restore: bool) -> int:
    project = resolve_project(args.project)
    known = {item["id"] for item in load_items()}
    unknown = [item_id for item_id in args.ids if item_id not in known]
    if unknown:
        raise UsageError(f"Unknown item: {', '.join(unknown)}. Known items: {', '.join(sorted(known))}.")
    state = load_state(project)
    dismissed = set(state["dismissed"])
    dismissed = dismissed - set(args.ids) if restore else dismissed | set(args.ids)
    state["dismissed"] = sorted(dismissed)
    save_state(project, state)
    name = "OK setup-restore" if restore else "OK setup-dismiss"
    print(f"{name}: dismissed={','.join(state['dismissed']) or '-'} file={os.path.join(project, STATE_FILE)}")
    return 0


APPLIERS = {
    "ktlint-editorconfig": apply_ktlint_editorconfig,
}


def command_apply(args: argparse.Namespace) -> int:
    project = resolve_project(args.project)
    applier = APPLIERS.get(args.id)
    if applier is None:
        hows = {item["id"]: item["how"] for item in load_items()}
        if args.id not in hows:
            raise UsageError(f"Unknown item: {args.id}. Known items: {', '.join(sorted(hows))}.")
        raise UsageError(
            f"'{args.id}' has no script: it needs decisions about the project. Follow {hows[args.id]} instead. "
            f"Items with a script: {', '.join(sorted(APPLIERS))}."
        )
    added = applier(project)
    print(f"OK setup-apply: item={args.id} added={added} project={project}")
    return 0


def notice_line(project: str) -> str | None:
    """The line check_style.py prints when a report is due, or None. Reads the project only when it has to."""
    state = load_state(project)
    version = setup_version()
    if state["seen"] == version:
        return None
    data = collect(project, state)
    if not due(data):
        return None
    reason = "first-time" if state["seen"] is None else "skill-updated"
    return summary_line("SETUP kotlin-style", data, extra=f" reason={reason}")


def command_notice(args: argparse.Namespace) -> int:
    line = notice_line(resolve_project(args.project))
    if line:
        print(line)
    return 0


def resolve_project(path: str) -> str:
    project = os.path.abspath(path)
    if not os.path.isdir(project):
        raise UsageError(f"No such directory: {path}. Pass the root of the project.")
    return project


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="setup_report.py", description="Setup report of the kotlin-style skill.")
    commands = parser.add_subparsers(dest="command", required=True)
    report = commands.add_parser("report", help="write the HTML report")
    report.add_argument("project")
    report.add_argument("--out")
    report.add_argument("--json", action="store_true")
    for name, text in (("dismiss", "stop counting items as missing"), ("restore", "undo dismiss")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("project")
        sub.add_argument("ids", nargs="+")
    notice = commands.add_parser("notice", help="one line when a report is due")
    notice.add_argument("project")
    apply = commands.add_parser("apply", help="add an item that a script can add on its own")
    apply.add_argument("project")
    apply.add_argument("id")
    args = parser.parse_args(argv)
    try:
        if args.command == "report":
            return command_report(args)
        if args.command == "notice":
            return command_notice(args)
        if args.command == "apply":
            return command_apply(args)
        return command_dismiss(args, restore=args.command == "restore")
    except (UsageError, preview_root.UsageError) as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
