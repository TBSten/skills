#!/usr/bin/env python3
"""dev-kotlin-android-app の決定的な作業をまとめた script。

AI はこの script を読解・書き換え・再実装せず、そのまま実行する。

usage:
  dev_app.py inspect   [--project DIR]
      プロジェクトの状態 (KMP か・Compose か・platform・入っている skill / rule・記録) を JSON で出す
  dev_app.py plan      [--project DIR] [--platforms android,desktop,web]
      platform の勧めと、入れる部品の案 (default: always / recommended / on-demand) を JSON で出す
  dev_app.py install   [--project DIR] ID...
      skill を gh skill install で、rule を rules/install.sh で入れ、記録に selected として残す (入っていれば飛ばす)
  dev_app.py update    [--project DIR] ID...
      入っている skill を gh skill update で、rule を入れ直して最新にする。self はこの skill 自身 (catalog を含む)
  dev_app.py decline   [--project DIR] ID...
      勧められても入れないと決めた部品を記録する (verify で再び勧めない)
  dev_app.py platforms [--project DIR] android,desktop,web
      選んだ platform を記録する
  dev_app.py verify    [--project DIR] [--offline] [--fail-on-actions]
      記録・catalog・入っているものを突き合わせ、やることを JSON で出す

記録は <project>/.claude/dev-kotlin-android-app.json に置く (git に入れる)。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
BASE_PATH = SKILL_DIR / "assets" / "base.json"
CATALOG_PATH = SKILL_DIR / "assets" / "catalog.json"
SELF_NAME = "dev-kotlin-android-app"
STATE_REL = Path(".claude") / f"{SELF_NAME}.json"
RAW_BASE = "https://raw.githubusercontent.com/{repo}/{ref}"

PLATFORM_PATTERNS = {
    "android": [
        r"\bandroidTarget\s*[({]",
        r"\bandroidLibrary\s*\{",
        r"com\.android\.application",
        r"com\.android\.kotlin\.multiplatform\.library",
        r"libs\.plugins\.android\.?([Aa]pplication|[Kk]otlin\.?[Mm]ultiplatform\.?[Ll]ibrary|[Mm]ultiplatform\.?[Ll]ibrary)\b",
    ],
    "ios": [r"\bios(Arm64|X64|SimulatorArm64)\s*\("],
    "desktop": [r"\bjvm\s*\("],
    "web": [r"\bwasmJs\s*[({]", r"(?<![\w.])js\s*[({]"],
}
KMP_PATTERNS = [
    r"kotlin\(\s*\"multiplatform\"\s*\)",
    r"org\.jetbrains\.kotlin\.multiplatform",
    r"libs\.plugins\.kotlin\.?[Mm]ultiplatform\b",
]
COMPOSE_PATTERNS = [
    r"org\.jetbrains\.compose\b",
    r"libs\.plugins\.compose\.?[Mm]ultiplatform\b",
    r"libs\.plugins\.compose\.?[Cc]ompiler\b",
    r"org\.jetbrains\.kotlin\.plugin\.compose",
    r"kotlin\(\s*\"plugin\.compose\"\s*\)",
    r"\bcompose\s*=\s*true",
]
SKIP_DIRS = {"build", ".gradle", ".kotlin", ".git", ".idea", "node_modules", ".claude"}


def fail(what: str, why: str, fix: str, code: int = 1) -> "None":
    print(f"ERROR {SELF_NAME}: {what}\n  why: {why}\n  fix: {fix}", file=sys.stderr)
    sys.exit(code)


def emit(obj: object) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def load_catalog() -> dict:
    """手書きの base.json (platform・gap・改名) と、生成物の catalog.json (部品の一覧) を合わせる。"""
    base = json.loads(BASE_PATH.read_text(encoding="utf-8"))
    base["entries"] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))["entries"]
    return base


def next_step(entry: dict) -> dict:
    """入れた・更新した部品の次の一手。中身は各 skill が持つので、ここでは何を呼ぶかだけを返す。"""
    if entry["kind"] == "rule":
        return {"id": entry["id"], "do": "なし (rule は .claude/rules に置いた時点で効く)"}
    return {"id": entry["id"], "do": f"{entry['id']} skill を読み、setup の手順があれば実行する (無ければ使う場面が来るまで何もしない)"}


def entry_names(entry: dict) -> list[str]:
    return [entry["id"], *entry.get("renamedFrom", [])]


# ---------------------------------------------------------------- project


def gradle_files(project: Path) -> list[Path]:
    found = []
    for root, dirs, files in os.walk(project):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".gradle.kts") or f.endswith(".gradle"):
                found.append(Path(root) / f)
    return sorted(found)


def detect_project(project: Path) -> dict:
    files = gradle_files(project)
    text = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in files)
    # コメント行は見ない (wizard の雛形はコメントで target を例示することがある)
    text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))
    platforms = [p for p, pats in PLATFORM_PATTERNS.items() if any(re.search(x, text) for x in pats)]
    kmp = any(re.search(x, text) for x in KMP_PATTERNS)
    if not kmp and "desktop" in platforms:
        # Android だけのプロジェクトの jvm() は desktop ではない (JVM ライブラリなど)
        platforms.remove("desktop")
    return {
        "hasProject": bool(files),
        "gradleFiles": [str(f.relative_to(project)) for f in files],
        "kmp": kmp,
        "compose": any(re.search(x, text) for x in COMPOSE_PATTERNS),
        "platforms": platforms,
    }


# ---------------------------------------------------------------- state


def state_path(project: Path) -> Path:
    return project / STATE_REL


def load_state(project: Path) -> dict:
    p = state_path(project)
    if not p.exists():
        return {"platforms": [], "selected": [], "declined": []}
    data = json.loads(p.read_text(encoding="utf-8"))
    for k in ("platforms", "selected", "declined"):
        data.setdefault(k, [])
    return data


def save_state(project: Path, state: dict) -> None:
    p = state_path(project)
    p.parent.mkdir(parents=True, exist_ok=True)
    for k in ("selected", "declined"):
        state[k] = sorted(set(state[k]))
    p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- installed things


def skill_dirs(project: Path) -> list[tuple[str, Path]]:
    home = Path(os.environ.get("HOME", "~")).expanduser()
    return [
        ("project", project / ".claude" / "skills"),
        ("user", home / ".claude" / "skills"),
    ]


def read_frontmatter(skill_md: Path) -> str:
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    return m.group(1) if m else ""


def installed_skill(project: Path, names: list[str]) -> dict | None:
    for scope, base in skill_dirs(project):
        for name in names:
            md = base / name / "SKILL.md"
            if md.exists():
                fm = read_frontmatter(md)
                sha = re.search(r"github-tree-sha:\s*(\S+)", fm)
                return {
                    "name": name,
                    "scope": scope,
                    "path": str(md.parent),
                    "tracked": bool(sha),
                }
    return None


def installed_rule(project: Path, name: str) -> Path | None:
    p = project / ".claude" / "rules" / f"{name}.md"
    return p if p.exists() else None


def entry_status(project: Path, entry: dict) -> dict:
    if entry["kind"] == "skill":
        inst = installed_skill(project, entry_names(entry))
        if inst is None:
            return {"installed": False}
        return {"installed": True, "renamed": inst["name"] != entry["id"], **inst}
    rule = installed_rule(project, entry["id"])
    return {"installed": rule is not None, **({"path": str(rule)} if rule else {})}


# ---------------------------------------------------------------- gh


def gh_info() -> dict:
    gh = shutil.which("gh")
    if gh is None:
        return {"ok": False, "reason": "gh が見つからない", "fix": "GitHub CLI 2.90 以降を入れる (https://cli.github.com/)"}
    r = subprocess.run([gh, "skill", "--help"], capture_output=True, text=True)
    if r.returncode != 0:
        ver = subprocess.run([gh, "--version"], capture_output=True, text=True).stdout.splitlines()[:1]
        return {
            "ok": False,
            "reason": f"gh に skill コマンドが無い ({' '.join(ver)})",
            "fix": "gh を更新する (brew upgrade gh など)。gh skill は 2.90 以降のプレビュー機能",
        }
    return {"ok": True}


def require_gh() -> str:
    info = gh_info()
    if not info["ok"]:
        fail("gh skill が使えない", info["reason"], info["fix"])
    return shutil.which("gh")  # type: ignore[return-value]


def git_root(project: Path) -> Path | None:
    r = subprocess.run(["git", "-C", str(project), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 else None


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def gh_updates(project: Path, names: list[str]) -> list[str]:
    """gh skill update --dry-run の出力から、更新のある skill 名を拾う。"""
    if not names:
        return []
    gh = require_gh()
    r = run([gh, "skill", "update", "--dry-run", *names], project)
    if r.returncode != 0:
        fail("gh skill update --dry-run が失敗した", r.stderr.strip() or r.stdout.strip(), "ネットワークと gh auth status を確かめる")
    found = []
    for line in r.stdout.splitlines():
        m = re.match(r"^\s*•\s*(\S+)\s+\(", line)
        if m:
            found.append(m.group(1))
    return found


def fetch_text(url: str) -> str | None:
    try:
        with urllib.request.urlopen(url, timeout=30) as res:  # noqa: S310 (raw.githubusercontent.com のみ)
            return res.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError):
        return None


def rule_drift(catalog: dict, project: Path, rule_id: str) -> bool | None:
    local = installed_rule(project, rule_id)
    if local is None:
        return None
    url = RAW_BASE.format(repo=catalog["repo"], ref="main") + f"/rules/{rule_id}/RULE.md"
    remote = fetch_text(url)
    if remote is None:
        return None
    digest = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()  # noqa: E731
    return digest(remote) != digest(local.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- plan logic


def applicable(entry: dict, proj: dict, platforms: list[str]) -> tuple[bool, str]:
    req = entry.get("requires", {})
    if req.get("kmp") and not proj["kmp"] and proj["hasProject"]:
        return False, "KMP のプロジェクトでない"
    if req.get("compose") and not proj["compose"] and proj["hasProject"]:
        return False, "Compose を使っていない"
    need = req.get("platforms", [])
    if need and not set(need) <= set(platforms):
        return False, f"platform {','.join(need)} が無い"
    return True, ""


def platform_advice(catalog: dict, platforms: list[str], declined: list[str]) -> list[dict]:
    out = []
    for pid, p in catalog["platforms"].items():
        if p["role"] != "dev" or pid in platforms or f"platform:{pid}" in declined:
            continue
        out.append({"platform": pid, "label": p["label"], "why": p["why"]})
    return out


def gap_applies(gap: dict, proj: dict, platforms: list[str]) -> bool:
    if gap["id"] == "base-project":
        return not proj["hasProject"]
    req = gap.get("requires", {})
    if req.get("kmp") is False and not (proj["hasProject"] and not proj["kmp"]):
        return False
    return set(req.get("platforms", [])) <= set(platforms)


def build_plan(catalog: dict, project: Path, platforms: list[str]) -> dict:
    proj = detect_project(project)
    state = load_state(project)
    plats = platforms or list(dict.fromkeys([*state["platforms"], *proj["platforms"]]))
    entries = []
    for e in catalog["entries"]:
        ok, why = applicable(e, proj, plats)
        st = entry_status(project, e)
        entries.append(
            {
                "id": e["id"],
                "kind": e["kind"],
                "default": e["default"],
                "summary": e["summary"],
                "applicable": ok,
                **({"notApplicableBecause": why} if not ok else {}),
                "installed": st["installed"],
                "declined": e["id"] in state["declined"],
                "preselect": ok and e["default"] in ("always", "recommended") and e["id"] not in state["declined"],
            }
        )
    gaps = [
        {"id": g["id"], "purpose": g["purpose"], "instead": g["instead"]}
        for g in catalog["gaps"]
        if gap_applies(g, proj, plats)
    ]
    missing_targets = [p for p in plats if proj["hasProject"] and p not in proj["platforms"]]
    return {
        "project": proj,
        "platforms": plats,
        "addPlatforms": platform_advice(catalog, plats, state["declined"]),
        "missingTargets": missing_targets,
        "entries": entries,
        "gaps": gaps,
    }


# ---------------------------------------------------------------- commands


def cmd_inspect(args: argparse.Namespace) -> None:
    catalog = load_catalog()
    project = args.project
    emit(
        {
            "project": detect_project(project),
            "gh": gh_info(),
            "gitRoot": str(git_root(project) or ""),
            "state": load_state(project) if state_path(project).exists() else None,
            "installed": {e["id"]: entry_status(project, e) for e in catalog["entries"]},
        }
    )


def cmd_plan(args: argparse.Namespace) -> None:
    emit(build_plan(load_catalog(), args.project, split(args.platforms)))


def split(s: str | None) -> list[str]:
    return [x.strip() for x in (s or "").split(",") if x.strip()]


def find_entries(catalog: dict, ids: list[str]) -> list[dict]:
    by_id = {e["id"]: e for e in catalog["entries"]}
    unknown = [i for i in ids if i not in by_id]
    if unknown:
        fail(
            f"catalog に無い ID: {', '.join(unknown)}",
            "assets/catalog.json の entries に載っていない",
            f"使える ID: {', '.join(by_id)}",
        )
    return [by_id[i] for i in ids]


def require_git(project: Path) -> Path:
    root = git_root(project)
    if root is None:
        fail(
            f"{project} が git リポジトリでない",
            "gh skill install --scope project は git リポジトリの root の .claude/skills に入れる",
            "先に git init する",
        )
    if root.resolve() != project.resolve():
        fail(
            f"--project ({project}) が git の root ({root}) でない",
            "skill は git の root の .claude/skills に入るため、記録と置き場所がずれる",
            f"--project {root} で実行する",
        )
    return root  # type: ignore[return-value]


def install_rule(catalog: dict, project: Path, rule_id: str) -> None:
    url = RAW_BASE.format(repo=catalog["repo"], ref="main") + "/rules/install.sh"
    script = fetch_text(url)
    if script is None:
        fail(f"rule {rule_id} を入れられない", f"{url} を取得できない", "ネットワークを確かめて再実行する")
    r = subprocess.run(["bash", "-s", "--", rule_id], input=script, cwd=project, capture_output=True, text=True)
    if r.returncode != 0:
        fail(f"rule {rule_id} の install が失敗した", (r.stderr or r.stdout).strip()[-800:], "出力を見て直し、再実行する")


def install_skill(gh: str, catalog: dict, project: Path, name: str, force: bool) -> None:
    cmd = [gh, "skill", "install", catalog["repo"], f"skills/{name}", "--agent", "claude-code", "--scope", "project"]
    if force:
        cmd.append("--force")
    r = run(cmd, project)
    if r.returncode != 0:
        fail(f"skill {name} の install が失敗した", (r.stderr or r.stdout).strip()[-800:], "出力を見て直し、再実行する")


def cmd_install(args: argparse.Namespace) -> None:
    catalog = load_catalog()
    project = args.project
    require_git(project)
    entries = find_entries(catalog, args.ids)
    gh = require_gh() if any(e["kind"] == "skill" for e in entries) else ""
    state = load_state(project)
    results = []
    for e in entries:
        st = entry_status(project, e)
        if st["installed"] and not st.get("renamed"):
            results.append({"id": e["id"], "result": "already-installed"})
        elif e["kind"] == "skill":
            install_skill(gh, catalog, project, e["id"], force=False)
            results.append({"id": e["id"], "result": "installed", **({"oldPath": st["path"]} if st.get("renamed") else {})})
        else:
            install_rule(catalog, project, e["id"])
            results.append({"id": e["id"], "result": "installed"})
        state["selected"].append(e["id"])
        state["declined"] = [d for d in state["declined"] if d != e["id"]]
    save_state(project, state)
    emit({"results": results, "next": [next_step(e) for e in entries if e["kind"] == "skill"]})


def cmd_update(args: argparse.Namespace) -> None:
    catalog = load_catalog()
    project = args.project
    require_git(project)
    results = []
    if "self" in args.ids:
        # この skill 自身 (catalog を含む) を先に最新にする。新しい catalog で verify をやり直す
        gh = require_gh()
        inst = installed_skill(project, [SELF_NAME])
        if inst is None:
            fail(f"{SELF_NAME} が .claude/skills にも ~/.claude/skills にも無い", "gh skill で入れていない (plugin で入れた場合は plugin の更新で最新になる)", f"gh skill install {catalog['repo']} skills/{SELF_NAME} --agent claude-code --scope project")
        r = run([gh, "skill", "update", "--all", SELF_NAME], project)
        if r.returncode != 0:
            fail(f"{SELF_NAME} の update が失敗した", (r.stderr or r.stdout).strip()[-800:], "出力を見て直し、再実行する")
        results.append({"id": SELF_NAME, "result": "updated", "next": "verify をやり直す"})
    entries = find_entries(catalog, [i for i in args.ids if i != "self"])
    skills = [e for e in entries if e["kind"] == "skill"]
    if skills:
        gh = require_gh()
        for e in skills:
            st = entry_status(project, e)
            if not st["installed"]:
                results.append({"id": e["id"], "result": "not-installed"})
                continue
            if st.get("renamed") or not st.get("tracked"):
                install_skill(gh, catalog, project, e["id"], force=True)
                results.append({"id": e["id"], "result": "reinstalled", **({"oldPath": st["path"]} if st.get("renamed") else {})})
                continue
            r = run([gh, "skill", "update", "--all", st["name"]], project)
            if r.returncode != 0:
                fail(f"skill {e['id']} の update が失敗した", (r.stderr or r.stdout).strip()[-800:], "出力を見て直し、再実行する")
            results.append({"id": e["id"], "result": "updated"})
    for e in entries:
        if e["kind"] == "rule":
            install_rule(catalog, project, e["id"])
            results.append({"id": e["id"], "result": "reinstalled"})
    emit({"results": results, "next": [next_step(e) for e in entries if e["kind"] == "skill"]})


def cmd_decline(args: argparse.Namespace) -> None:
    catalog = load_catalog()
    valid = {e["id"] for e in catalog["entries"]} | {f"platform:{p}" for p in catalog["platforms"]}
    unknown = [i for i in args.ids if i not in valid]
    if unknown:
        fail(f"知らない ID: {', '.join(unknown)}", "catalog の entries の ID か platform:<id> でない", f"使える ID: {', '.join(sorted(valid))}")
    state = load_state(args.project)
    state["declined"] += args.ids
    state["selected"] = [x for x in state["selected"] if x not in args.ids]
    save_state(args.project, state)
    emit({"declined": sorted(set(state["declined"]))})


def cmd_platforms(args: argparse.Namespace) -> None:
    catalog = load_catalog()
    plats = split(args.value)
    unknown = [p for p in plats if p not in catalog["platforms"]]
    if unknown or not plats:
        fail(f"知らない platform: {', '.join(unknown) or '(空)'}", "catalog の platforms に無い", f"使える値: {', '.join(catalog['platforms'])}")
    state = load_state(args.project)
    state["platforms"] = plats
    save_state(args.project, state)
    emit({"platforms": plats})


def cmd_verify(args: argparse.Namespace) -> None:
    catalog = load_catalog()
    project = args.project
    state = load_state(project)
    plan = build_plan(catalog, project, [])

    missing, renamed, installed_skills, rule_ids = [], [], [], []
    for e in catalog["entries"]:
        st = entry_status(project, e)
        if e["id"] in state["selected"] and not st["installed"]:
            missing.append(e["id"])
        if st.get("renamed"):
            renamed.append({"id": e["id"], "oldPath": st["path"]})
        if st["installed"] and e["kind"] == "skill" and st.get("tracked") and not st.get("renamed"):
            installed_skills.append(st["name"])
        if st["installed"] and e["kind"] == "rule":
            rule_ids.append(e["id"])

    self_inst = installed_skill(project, [SELF_NAME])
    updates: list[str] = []
    drift: list[str] = []
    offline_reason = None
    if args.offline:
        offline_reason = "--offline"
    elif not gh_info()["ok"]:
        offline_reason = gh_info()["reason"]
    else:
        names = installed_skills + ([SELF_NAME] if self_inst and self_inst["tracked"] else [])
        updates = gh_updates(project, names)
        drift = [r for r in rule_ids if rule_drift(catalog, project, r)]

    new_entries = [
        {"id": x["id"], "default": x["default"], "summary": x["summary"]}
        for x in plan["entries"]
        if x["applicable"]
        and x["id"] not in state["selected"]
        and x["id"] not in state["declined"]
        and not x["installed"]
        and x["default"] in ("always", "recommended")
    ]
    platform_gap = [p for p in detect_project(project)["platforms"] if p not in state["platforms"]] if state["platforms"] else []

    report = {
        "selfUpdate": SELF_NAME in updates,
        "updates": [u for u in updates if u != SELF_NAME],
        "rulesChanged": drift,
        "renamed": renamed,
        "missing": missing,
        "newEntries": new_entries,
        "addPlatforms": plan["addPlatforms"],
        "platformsNotRecorded": platform_gap,
        "gaps": plan["gaps"],
        "online": offline_reason is None,
        **({"offlineReason": offline_reason} if offline_reason else {}),
        "stateFile": str(state_path(project)) if state_path(project).exists() else None,
    }
    actions = sum(
        len(report[k]) for k in ("updates", "rulesChanged", "renamed", "missing", "newEntries", "addPlatforms")
    ) + int(report["selfUpdate"])
    report["actions"] = actions
    emit(report)
    if args.fail_on_actions and actions:
        sys.exit(3)


def main() -> None:
    ap = argparse.ArgumentParser(prog="dev_app.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name: str, fn, *extra) -> argparse.ArgumentParser:
        p = sub.add_parser(name)
        p.add_argument("--project", type=Path, default=Path.cwd())
        p.set_defaults(fn=fn)
        return p

    add("inspect", cmd_inspect)
    add("plan", cmd_plan).add_argument("--platforms")
    add("install", cmd_install).add_argument("ids", nargs="+")
    add("update", cmd_update).add_argument("ids", nargs="+")
    add("decline", cmd_decline).add_argument("ids", nargs="+")
    add("platforms", cmd_platforms).add_argument("value")
    v = add("verify", cmd_verify)
    v.add_argument("--offline", action="store_true")
    v.add_argument("--fail-on-actions", action="store_true")

    args = ap.parse_args()
    args.project = args.project.resolve()
    if not args.project.is_dir():
        fail(f"--project {args.project} が無い", "ディレクトリでない", "プロジェクトの root を渡す")
    args.fn(args)


if __name__ == "__main__":
    main()
