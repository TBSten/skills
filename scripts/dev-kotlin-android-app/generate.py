#!/usr/bin/env python3
"""dev-kotlin-android-app が勧める部品の一覧 skills/dev-kotlin-android-app/assets/catalog.json を生成する。

入力 (SSoT):
  - skills/<name>/SKILL.md の metadata.dev-kotlin-android-app (と -requires)
  - rules/<name>.md の frontmatter の dev-kotlin-android-app (と -requires)
  - skills/dev-kotlin-android-app/assets/libraries.json (とりあえず入れておくライブラリ。skill / rule と違い frontmatter が無いので手書き)
  - skills/dev-kotlin-android-app/assets/base.json の renames / removed (改名・削除の記録)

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
LIBRARY_KEYS = ("with", "docs", "versions", "plugins", "artifacts", "moduleAppend", "files", "androidDesugaringBelowApi", "notes")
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
    for lib in json.loads(LIBRARIES.read_text(encoding="utf-8"))["libraries"]:
        where = f"{LIBRARIES.relative_to(ROOT)} の {lib.get('id')}"
        for k in ("id", "default", "summary"):
            if not lib.get(k):
                die(f"{where} に {k} が無い", "ライブラリを入れる script が使う", f"{k} を書く")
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
        bad = [r for r in lib.get("requires", []) if r not in REQUIRES]
        if bad:
            die(f"{where} の requires に知らない値: {' '.join(bad)}", f"使えるのは {' '.join(REQUIRES)}", "値を直す")
        if lib["default"] not in ORDER:
            die(f"{where} の default '{lib['default']}' が不正", " / ".join(ORDER), "値を直す (載せないなら一覧から消して removed に足す)")
        if lib["id"] in {e["id"] for e in entries}:
            die(f"{where} の id が skill / rule と重なる", "install / decline は ID で部品を選ぶ", "別の id にする")
        entries.append(
            {
                "id": lib["id"],
                "kind": "library",
                "default": lib["default"],
                "requires": {r: True for r in lib.get("requires", [])},
                "renamedFrom": sorted(old for old, new in renames.items() if new == lib["id"]),
                "summary": lib["summary"],
                **{k: lib[k] for k in LIBRARY_KEYS if k in lib},
            }
        )
    libs = {e["id"] for e in entries if e["kind"] == "library"}
    for e in entries:
        missing = [w for w in e.get("with", []) if w not in libs]
        if missing:
            die(f"{LIBRARIES.relative_to(ROOT)} の {e['id']} の with に無い library: {' '.join(missing)}", "with は libraries.json の id を指す", "id を直す")
    kind_order = {"skill": 0, "rule": 1, "library": 2}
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
        "$comment": "生成物。手で編集しない。scripts/dev-kotlin-android-app/generate.py が各 skill / rule の frontmatter と libraries.json から作る",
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
