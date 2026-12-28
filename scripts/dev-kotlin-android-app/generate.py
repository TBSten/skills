#!/usr/bin/env python3
"""dev-kotlin-android-app が勧める部品の一覧 skills/dev-kotlin-android-app/assets/catalog.json を生成する。

入力 (SSoT):
  - skills/<name>/SKILL.md の metadata.dev-kotlin-android-app (と -requires)
  - rules/<name>.md の frontmatter の dev-kotlin-android-app (と -requires)
  - skills/dev-kotlin-android-app/assets/libraries.json (とりあえず入れておくライブラリ。skill / rule と違い frontmatter が無いので手書き)
  - skills/dev-kotlin-android-app/assets/code.json (プロジェクトに置く Kotlin のコード。template は assets/ の中)
  - skills/dev-kotlin-android-app/assets/base.json の externalSkills (TBSten/skills 以外の repo の skill) と
    renames / removed (改名・削除の記録)

値:
  dev-kotlin-android-app:          always | recommended | on-demand | none
  dev-kotlin-android-app-requires: kmp / compose を空白区切り (省略可)

決まり:
  - group が「Kotlin / Android アプリ開発」の skill / rule (Archived 以外) は必ず dev-kotlin-android-app を書く (載せないなら none)
  - 他のグループの skill / rule は、書いたものだけが載る
  - 前の catalog.json にあった ID が消えたら、base.json の renames (旧名 → 新名) か removed に載せる

usage: generate.py [--check]
  --check : 書き込まず、catalog.json が生成結果と一致するかだけを見る (CI 用)
stdout: 成功時 "OK dev-kotlin-android-app catalog: entries=N" (--check では "OK dev-kotlin-android-app catalog: up to date")
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "dev-kotlin-android-app"
BASE = SKILL / "assets" / "base.json"
LIBRARIES = SKILL / "assets" / "libraries.json"
LIBRARY_KEYS = ("with", "docs", "versions", "plugins", "artifacts", "moduleAppend", "files", "androidDesugaringBelowApi", "place", "providedBy", "notes")
CODES = SKILL / "assets" / "code.json"
CODE_KEYS = ("with", "place", "subpackage", "declares", "files", "serializers", "notes")
EXTERNAL_SKILL_KEYS = ("repo", "path", "docs", "setupLast", "cli")
PLACES = ("app", "verification")
SOURCE_SETS = ("commonMain", "androidMain", "jvmMain", "iosMain", "wasmJsMain", "commonTest")
OUT = SKILL / "assets" / "catalog.json"
KEY = "dev-kotlin-android-app"
GROUP = "Kotlin / Android アプリ開発"
PHASES = ("always", "recommended", "on-demand", "none")
REQUIRES = ("kmp", "compose")
ORDER = {"always": 0, "recommended": 1, "on-demand": 2}


def die(what: str, why: str, fix: str) -> None:
    print(f"ERROR: {what}\n  why: {why}\n  fix: {fix}", file=sys.stderr)
    sys.exit(1)


def frontmatter(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        return []
    end = lines.index("---", 1)
    return lines[1:end]


def scalar(fm: list[str], key: str, indent: int) -> str | None:
    pre = " " * indent + key + ":"
    for line in fm:
        if line.startswith(pre) and (indent == 0 or not line[indent].isspace()):
            v = line[len(pre):].strip().strip("\"'")
            return v
    return None


def description(fm: list[str]) -> str:
    out, inside = [], False
    for line in fm:
        if line.startswith("description:"):
            inside = True
            v = line[len("description:"):].strip()
            if v and v[0] not in ">|":
                out.append(v)
            continue
        if inside:
            if line and not line[0].isspace():
                break
            out.append(line.strip())
    return " ".join(x for x in out if x)


def summary(desc: str) -> str:
    """description の最初の 1 文 (。か '. ' まで)。長ければ 120 文字で切る。"""
    m = re.match(r"(.+?(?:。|\.\s))", desc + " ")
    s = (m.group(1) if m else desc).strip()
    return s if len(s) <= 120 else s[:119] + "…"


def collect() -> list[dict]:
    items = []
    for md in sorted((ROOT / "skills").glob("*/SKILL.md")):
        fm = frontmatter(md)
        items.append(
            {
                "id": md.parent.name,
                "kind": "skill",
                "file": str(md.relative_to(ROOT)),
                "group": scalar(fm, "group", 2) or "",
                "status": scalar(fm, "status", 2) or "",
                "phase": scalar(fm, KEY, 2),
                "requires": scalar(fm, KEY + "-requires", 2),
                "summary": summary(description(fm)),
            }
        )
    for md in sorted((ROOT / "rules").glob("*.md")):
        if md.name.endswith(".ja.md") or not (ROOT / "rules" / md.stem / "RULE.md").exists():
            continue
        fm = frontmatter(md)
        body = md.read_text(encoding="utf-8").split("---", 2)[-1]
        para = next((p.strip() for p in body.split("\n\n") if p.strip() and not p.lstrip().startswith(("#", "[", "!"))), "")
        items.append(
            {
                "id": md.stem,
                "kind": "rule",
                "file": str(md.relative_to(ROOT)),
                "group": scalar(fm, "group", 0) or "",
                "status": scalar(fm, "status", 0) or "",
                "phase": scalar(fm, KEY, 0),
                "requires": scalar(fm, KEY + "-requires", 0),
                "summary": summary(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", " ".join(para.split()))),
            }
        )
    return items


def check_common(item: dict, where: str, taken: set[str]) -> None:
    """手書きの一覧 (libraries.json / code.json / externalSkills) に共通の決まり。"""
    for k in ("id", "default", "summary"):
        if not item.get(k):
            die(f"{where} に {k} が無い", "部品を入れる script が使う", f"{k} を書く")
    bad = [r for r in item.get("requires", []) if r not in REQUIRES]
    if bad:
        die(f"{where} の requires に知らない値: {' '.join(bad)}", f"使えるのは {' '.join(REQUIRES)}", "値を直す")
    if item["default"] not in ORDER:
        die(f"{where} の default '{item['default']}' が不正", " / ".join(ORDER), "値を直す (載せないなら一覧から消して removed に足す)")
    if item["id"] in taken:
        die(f"{where} の id がほかの部品と重なる", "install / decline は ID で部品を選ぶ", "別の id にする")


def handwritten(item: dict, kind: str, renames: dict[str, str], keys: tuple[str, ...]) -> dict:
    return {
        "id": item["id"],
        "kind": kind,
        "default": item["default"],
        "requires": {r: True for r in item.get("requires", [])},
        "renamedFrom": sorted(old for old, new in renames.items() if new == item["id"]),
        "summary": item["summary"],
        **{k: item[k] for k in keys if k in item},
    }


def check_code(code: dict, where: str, libraries: set[str]) -> None:
    if code.get("place") not in PLACES:
        die(f"{where} の place '{code.get('place')}' が不正", " / ".join(PLACES), "値を直す")
    if code["place"] == "app" and not code.get("subpackage"):
        die(f"{where} に subpackage が無い", "place: app のコードは <アプリの package>.<subpackage> に置く", "subpackage を書く")
    templates = [f["template"] for f in code.get("files", [])] + [s["template"] for s in code.get("serializers", []) if "template" in s]
    if not code.get("files"):
        die(f"{where} に files が無い", "置くものが無い", "files を書く")
    lost = [t for t in templates if not (SKILL / "assets" / t).is_file()]
    if lost:
        die(f"{where} の template が assets/ に無い: {' '.join(lost)}", "install がこのファイルを写す", "パスを直すか、ファイルを置く")
    sources = "\n".join((SKILL / "assets" / f["template"]).read_text(encoding="utf-8") for f in code["files"])
    keyword, _, name = code.get("declares", "").partition(" ")
    # class は、install がテストの仕組みに合わせて書く (template には無い)
    if keyword == "class" and name not in {Path(f["template"]).stem for f in code["files"] if "test" in f}:
        die(f"{where} の declares '{code.get('declares')}' が files のテストの名前と一致しない", "入っているかを declares の宣言で見分ける", "ファイル名とそろえる")
    if keyword != "class" and not re.search(rf"^{keyword} {re.escape(name)}\b", sources, re.M):
        die(f"{where} の declares '{code.get('declares')}' が files のどれにも無い", "入っているかを declares の宣言で見分ける", "template の宣言とそろえる")
    unknown = [s["library"] for s in code.get("serializers", []) if s["library"] not in libraries]
    if unknown:
        die(f"{where} の serializers に無い library: {' '.join(unknown)}", "library は libraries.json の id を指す", "id を直す")


def build() -> dict:
    base = json.loads(BASE.read_text(encoding="utf-8"))
    renames = {k: v for k, v in base.get("renames", {}).items() if not k.startswith("$")}
    removed = set(base.get("removed", []))

    entries = []
    for it in collect():
        if it["id"] == SKILL.name or it["status"] == "Archived":
            continue
        if it["phase"] is None:
            if it["group"] == GROUP:
                die(
                    f"{it['file']} に {KEY} が無い",
                    f"group「{GROUP}」の skill / rule は、dev-kotlin-android-app で勧めるかを必ず決める (追加漏れを防ぐため)",
                    f"frontmatter に `{KEY}: always | recommended | on-demand | none` を書く (skill は metadata の下)。"
                    f"KMP / Compose が前提なら `{KEY}-requires: kmp compose` も書く",
                )
            continue
        if it["phase"] not in PHASES:
            die(f"{it['file']} の {KEY} '{it['phase']}' が不正", f"{' / '.join(PHASES)} のどれか", "値を直す")
        if it["phase"] == "none":
            continue
        req = (it["requires"] or "").split()
        bad = [r for r in req if r not in REQUIRES]
        if bad:
            die(f"{it['file']} の {KEY}-requires に知らない値: {' '.join(bad)}", f"使えるのは {' '.join(REQUIRES)}", "値を直す")
        entries.append(
            {
                "id": it["id"],
                "kind": it["kind"],
                "default": it["phase"],
                "requires": {r: True for r in req},
                "renamedFrom": sorted(old for old, new in renames.items() if new == it["id"]),
                "summary": it["summary"],
            }
        )
    for ext in base.get("externalSkills", []):
        where = f"{BASE.relative_to(ROOT)} の externalSkills の {ext.get('id')}"
        check_common(ext, where, {e["id"] for e in entries})
        for k in ("repo", "path"):
            if not ext.get(k):
                die(f"{where} に {k} が無い", "gh skill install に渡す", f"{k} を書く")
        lost = [k for k in ("command", "latestOf", "install", "upgrade", "docs") if "cli" in ext and not ext["cli"].get(k)]
        if lost:
            die(f"{where} の cli に {', '.join(lost)} が無い", "端末のコマンドの版を見て、入れ方を案内する", "書く")
        entries.append(handwritten(ext, "skill", renames, EXTERNAL_SKILL_KEYS))
    for lib in json.loads(LIBRARIES.read_text(encoding="utf-8"))["libraries"]:
        where = f"{LIBRARIES.relative_to(ROOT)} の {lib.get('id')}"
        check_common(lib, where, {e["id"] for e in entries})
        if not lib.get("artifacts") and not lib.get("plugins"):
            die(f"{where} に artifacts も plugins も無い", "入れるものが無い", "artifacts か plugins を書く")
        keys = lib.get("versions", {})
        for item in lib.get("artifacts", []) + lib.get("plugins", []):
            if item.get("version") not in keys:
                die(f"{where} の {item.get('alias')} の version '{item.get('version')}' が versions に無い", "[versions] に書く名前を versions で決める", "versions に足すか version を直す")
            if item.get("configuration") and item.get("sourceSet"):
                die(f"{where} の {item.get('alias')} に configuration と sourceSet の両方がある", "configuration は sourceSets の外の dependencies に入れる", "どちらかにする")
            if item.get("sourceSet", "commonMain") not in SOURCE_SETS:
                die(f"{where} の {item.get('alias')} の sourceSet が不正", " / ".join(SOURCE_SETS), "値を直す")
        if lib.get("place") not in (None, "verification"):
            die(f"{where} の place '{lib['place']}' が不正", "library に書けるのは verification だけ (無ければアプリの module に入れる)", "値を直す")
        entries.append(handwritten(lib, "library", renames, LIBRARY_KEYS))
    libs = {e["id"] for e in entries if e["kind"] == "library"}
    for code in json.loads(CODES.read_text(encoding="utf-8"))["codes"]:
        where = f"{CODES.relative_to(ROOT)} の {code.get('id')}"
        check_common(code, where, {e["id"] for e in entries})
        check_code(code, where, libs)
        entries.append(handwritten(code, "code", renames, CODE_KEYS))
    codes = {e["id"] for e in entries if e["kind"] == "code"}
    for e in entries:
        allowed = libs | codes if e["kind"] == "code" else libs
        missing = [w for w in e.get("with", []) if w not in allowed]
        if missing:
            die(f"{e['id']} の with に無い部品: {' '.join(missing)}", "with は libraries.json の id (code.json からは code.json の id も) を指す", "id を直す")
    kind_order = {"skill": 0, "rule": 1, "library": 2, "code": 3}
    entries.sort(key=lambda e: (ORDER[e["default"]], kind_order[e["kind"]], e["id"]))

    if OUT.exists():
        prev = {e["id"] for e in json.loads(OUT.read_text(encoding="utf-8"))["entries"]}
        now = {e["id"] for e in entries}
        lost = sorted(i for i in prev - now if i not in renames and i not in removed)
        if lost:
            die(
                f"前の catalog.json にあった {', '.join(lost)} が無くなった",
                "改名・削除・Archived・none に変えたのに記録が無いと、入れている人の verify が古い名前を追えない",
                f"{BASE.relative_to(ROOT)} の renames に \"旧名\": \"新名\" を、外しただけなら removed に ID を足す",
            )

    return {
        "$comment": "生成物。手で編集しない。scripts/dev-kotlin-android-app/generate.py が各 skill / rule の frontmatter・libraries.json・code.json・base.json の externalSkills から作る",
        "entries": entries,
    }


def main() -> None:
    check = "--check" in sys.argv[1:]
    generated = json.dumps(build(), ensure_ascii=False, indent=2) + "\n"
    if check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != generated:
            die(
                f"{OUT.relative_to(ROOT)} が frontmatter と一致しない",
                "skill / rule の追加・改名・dev-kotlin-android-app の値の変更の後に再生成していない (または手で編集した)",
                "scripts/marketplace/generate.sh (中で generate.py も回る) を実行して差分をコミットする",
            )
        print("OK dev-kotlin-android-app catalog: up to date")
        return
    OUT.write_text(generated, encoding="utf-8")
    print(f"OK dev-kotlin-android-app catalog: entries={len(json.loads(generated)['entries'])}")


if __name__ == "__main__":
    main()
