#!/usr/bin/env python3
"""dev-kotlin-android-app の決定的な作業をまとめた script。

AI はこの script を読解・書き換え・再実装せず、そのまま実行する。

usage:
  dev_app.py inspect   [--project DIR]
      プロジェクトの状態 (KMP か・Compose か・platform・入っている skill / rule・記録) を JSON で出す
  dev_app.py plan      [--project DIR] [--platforms android,desktop,web]
      platform の勧めと、入れる部品の案 (default: always / recommended / on-demand) を JSON で出す
  dev_app.py install   [--project DIR] [--module :composeApp] [--package com.example.app] ID...
      skill を gh skill install で、rule を rules/install.sh で入れ、記録に selected として残す (入っていれば飛ばす)
      library は最新の安定版を gradle/libs.versions.toml に書き、module の plugins と source set ごとの dependencies
      (KMP でなければ dependencies) に足す。with に書いた library も先に入れる。候補の module が 2 つ以上なら --module で選ぶ
      code は assets/ の Kotlin のファイルを、アプリの package (--package で変えられる) に合わせて置く
      Konsist のテストは katachi の :architecture-test に置く。まだ無ければ result: waiting を返すので、katachi の setup のあとにやり直す
      (katachi を断っていれば :konsist-test を作って置く)
  dev_app.py update    [--project DIR] ID...
      入っている skill を gh skill update で、rule を入れ直して最新にする。self はこの skill 自身 (catalog を含む)
      library の版は上げない (Renovate / Dependabot など依存の更新の仕組みに任せる)
  dev_app.py decline   [--project DIR] ID...
      勧められても入れないと決めた部品を記録する (verify で再び勧めない)
  dev_app.py platforms [--project DIR] android,desktop,web
      選んだ platform を記録する
  dev_app.py verify    [--project DIR] [--offline] [--fail-on-actions]
      記録・catalog・入っているもの (端末の CLI も) を突き合わせ、やることを JSON で出す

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
import time
import urllib.error
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS = SKILL_DIR / "assets"
BASE_PATH = ASSETS / "base.json"
CATALOG_PATH = ASSETS / "catalog.json"
SELF_NAME = "dev-kotlin-android-app"
STATE_REL = Path(".claude") / f"{SELF_NAME}.json"
RAW_BASE = "https://raw.githubusercontent.com/{repo}/{ref}"
# 版を調べる先。central は Maven Central と、その Google のミラー (Maven Central が 429 を返す環境がある)
MAVEN_METADATA = {
    "central": [
        "https://repo1.maven.org/maven2/{path}/maven-metadata.xml",
        "https://maven-central.storage-download.googleapis.com/maven2/{path}/maven-metadata.xml",
    ],
    "google": ["https://dl.google.com/android/maven2/{path}/maven-metadata.xml"],
}
TOML_REL = Path("gradle") / "libs.versions.toml"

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
    if entry["kind"] == "library":
        return {"id": entry["id"], "do": "results の todo を行い、Gradle の sync / build が通るかを確かめる", "docs": entry.get("docs", "")}
    if entry["kind"] == "code":
        return {"id": entry["id"], "do": "results の todo を行い、build とテストが通るかを確かめる"}
    if entry.get("setupLast"):
        return {"id": entry["id"], "do": f"ほかの skill の setup が全部終わってから、{entry['id']} skill を読んで setup を行う (ほかの skill が置くファイルも調べるため)"}
    return {"id": entry["id"], "do": f"{entry['id']} skill を読み、setup の手順があれば実行する (無ければ使う場面が来るまで何もしない)"}


def next_steps(entries: list[dict], waiting: list[dict]) -> list[dict]:
    """引き継ぐ順。setupLast の skill はほかの後、それを待っている部品は最後。"""
    waiting_ids = [e["id"] for e in waiting]
    ready = [e for e in entries if e["id"] not in waiting_ids]
    steps = [next_step(e) for e in sorted(ready, key=lambda e: bool(e.get("setupLast")))]
    if waiting:
        steps.append({"id": " ".join(waiting_ids), "do": WAITING_DO.format(ids=" ".join(waiting_ids))})
    return steps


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
    if entry["kind"] == "library":
        return library_status(project, entry)
    if entry["kind"] == "code":
        return code_status(project, entry)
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


FETCH_ERRORS: dict[str, str] = {}  # url -> 最後の失敗の理由 (fail の why に出す)


def fetch_text(url: str, tries: int = 3) -> str | None:
    """一時的な失敗で止まらないよう、少し待って取り直す。404 は取り直さない。

    Python の HTTPS が証明書の確認で落ちる環境 (sandbox の中で OS の証明書が読めないなど) があるので、
    urllib で取れなければ curl にも頼む。
    """
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as res:  # noqa: S310 (raw.githubusercontent.com と Maven のみ)
                return res.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            FETCH_ERRORS[url] = f"HTTP {e.code}"
            if e.code == 404:
                return None
        except (urllib.error.URLError, TimeoutError) as e:
            FETCH_ERRORS[url] = f"{type(e).__name__}: {getattr(e, 'reason', e)}"
        curl = shutil.which("curl")
        if curl:
            r = subprocess.run([curl, "-fsSL", "--max-time", "30", url], capture_output=True, text=True)
            if r.returncode == 0:
                return r.stdout
            if r.returncode == 22 and "404" in r.stderr:
                return None
            FETCH_ERRORS[url] += f" / curl: {r.stderr.strip()[-200:]}"
        if attempt < tries - 1:
            time.sleep(2 * (attempt + 1))
    return None


def fetch_why(*urls: str) -> str:
    return " と ".join(f"{u} を取得できない ({FETCH_ERRORS.get(u, '理由不明')})" for u in urls)


def rule_drift(catalog: dict, project: Path, rule_id: str) -> bool | None:
    local = installed_rule(project, rule_id)
    if local is None:
        return None
    url = RAW_BASE.format(repo=catalog["repo"], ref="main") + f"/rules/{rule_id}/RULE.md"
    remote = fetch_text(url)  # 取得の失敗は None (verify が rulesUnchecked に出す。「差分なし」にしない)
    if remote is None:
        return None
    digest = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()  # noqa: E731
    return digest(remote) != digest(local.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- library


def read_toml(project: Path) -> str | None:
    p = project / TOML_REL
    return p.read_text(encoding="utf-8") if p.exists() else None


def toml_section(text: str, name: str) -> tuple[int, int] | None:
    """[name] の中身の行範囲 (見出しの次の行から、次の見出しの前まで)。"""
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.strip() == f"[{name}]"), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^\s*\[", lines[i])), len(lines))
    return start + 1, end


def toml_entries(text: str, section: str) -> list[tuple[str, str]]:
    sec = toml_section(text, section)
    if sec is None:
        return []
    out = []
    for line in text.splitlines()[sec[0]:sec[1]]:
        m = re.match(r"^\s*([A-Za-z0-9_.-]+)\s*=\s*(.+)$", line)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def toml_library_alias(text: str, module: str) -> str | None:
    """[libraries] で module を指している alias。module = "g:a" / group + name / "g:a:v" の 3 つの書き方を見る。"""
    group, name = module.split(":")
    for alias, value in toml_entries(text, "libraries"):
        if (
            re.search(rf'module\s*=\s*"{re.escape(module)}"', value)
            or (re.search(rf'group\s*=\s*"{re.escape(group)}"', value) and re.search(rf'name\s*=\s*"{re.escape(name)}"', value))
            or re.match(rf'"{re.escape(module)}:[^"]+"', value)
        ):
            return alias
    return None


def toml_plugin_alias(text: str, plugin_id: str) -> str | None:
    for alias, value in toml_entries(text, "plugins"):
        if re.search(rf'id\s*=\s*"{re.escape(plugin_id)}"', value) or re.match(rf'"{re.escape(plugin_id)}:[^"]+"', value):
            return alias
    return None


def toml_has_key(text: str, section: str, key: str) -> bool:
    return any(k == key for k, _ in toml_entries(text, section))


def accessor(alias: str, plugin: bool = False) -> str:
    return ("libs.plugins." if plugin else "libs.") + re.sub(r"[-_]", ".", alias)


def code_of(f: Path) -> str:
    text = f.read_text(encoding="utf-8", errors="replace")
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("//"))


def primary(entry: dict) -> tuple[str, dict]:
    """入っているかを見る目印。最初の artifact (無ければ最初の plugin)。"""
    if entry.get("artifacts"):
        return "artifact", entry["artifacts"][0]
    return "plugin", entry["plugins"][0]


def module_patterns(toml: str, module: str) -> list[str]:
    """build ファイルで依存 module を使っている書き方 (座標の直書きか、version catalog の alias)。"""
    alias = toml_library_alias(toml, module)
    return [re.escape(module) + ":"] + ([re.escape(accessor(alias)) + r"(?![\w.])"] if alias else [])


def plugin_patterns(toml: str, plugin_id: str) -> list[str]:
    """build ファイルで plugin を適用している書き方 (apply false は除く)。"""
    alias = toml_plugin_alias(toml, plugin_id)
    pats = [rf'id\(\s*"{re.escape(plugin_id)}"\s*\)(?!.*apply\s+false)']
    return pats + ([re.escape(accessor(alias, plugin=True)) + r"\s*\)(?!\s*apply\s+false)"] if alias else [])


def library_users(project: Path, entry: dict) -> list[str]:
    """ライブラリを使っている build ファイル (version catalog 経由か、座標・plugin ID の直書き)。"""
    toml = read_toml(project) or ""
    kind, item = primary(entry)
    if kind == "artifact":
        pats = [p for m in (item["module"], *entry.get("providedBy", [])) for p in module_patterns(toml, m)]
    else:
        pats = plugin_patterns(toml, item["id"])
    return [str(f.relative_to(project)) for f in gradle_files(project) if any(re.search(x, code_of(f)) for x in pats)]


def library_status(project: Path, entry: dict) -> dict:
    users = library_users(project, entry)
    return {"installed": bool(users), **({"usedIn": users} if users else {})}


def latest_stable(coordinate: str, repo: str, prerelease: bool = False) -> str:
    """最新の安定版。prerelease なら alpha / beta / rc も含めた最新 (maven-metadata の release)。"""
    group, name = coordinate.split(":")
    path = f"{group.replace('.', '/')}/{name}"
    urls = [u.format(path=path) for u in MAVEN_METADATA[repo]]
    xml = next((x for x in map(fetch_text, urls) if x is not None), None)
    if xml is None:
        fail(f"{coordinate} の最新版を調べられない", fetch_why(*urls), "ネットワークを確かめて再実行する")
    if prerelease:
        m = re.search(r"<release>([^<]+)</release>", xml or "")
        if m:
            return m.group(1)
    versions = [v for v in re.findall(r"<version>([^<]+)</version>", xml or "") if re.fullmatch(r"\d+(\.\d+)*", v)]
    if not versions:
        fail(f"{coordinate} の安定版が見つからない", f"{urls[0]} に数字だけの版が無い", "libraries.json の latestOf を確かめる")
    return max(versions, key=version_key)


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", version))


def latest_or_none(coordinate: str, repo: str) -> str | None:
    """最新の安定版。調べられなければ None (止めない)。"""
    group, name = coordinate.split(":")
    path = f"{group.replace('.', '/')}/{name}"
    xml = next((x for x in (fetch_text(u.format(path=path)) for u in MAVEN_METADATA[repo]) if x is not None), "")
    versions = [v for v in re.findall(r"<version>([^<]+)</version>", xml) if re.fullmatch(r"\d+(\.\d+)*", v)]
    return max(versions, key=version_key) if versions else None


def insert_toml_line(text: str, section: str, line: str) -> str:
    """[section] の最後の中身の行の後に line を足す。section が無ければ末尾に作る。"""
    lines = text.splitlines()
    sec = toml_section(text, section)
    if sec is None:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ["", f"[{section}]", line]
    else:
        at = sec[1]
        while at > sec[0] and not lines[at - 1].strip():
            at -= 1
        lines.insert(at, line)
    return "\n".join(lines) + "\n"


def source_set_deps(name: str) -> re.Pattern:
    """<name>.dependencies { / <name> { dependencies { / val <name> by getting { dependencies { の開き括弧の行。"""
    return re.compile(
        rf"^[ \t]*(?:{name}\.dependencies|(?:val\s+)?{name}(?:\s+by\s+getting)?\s*\{{\s*dependencies)\s*\{{[ \t]*$",
        re.M,
    )


TOP_DEPS = re.compile(r"^dependencies\s*\{[ \t]*$", re.M)
PLUGINS_BLOCK = re.compile(r"^plugins\s*\{[ \t]*$", re.M)
ANDROID_APP = [r"com\.android\.application", r"libs\.plugins\.android\.?[Aa]pplication\b"]
# source set → その source set が要る platform (無い platform の source set には足さない)
SOURCE_SET_PLATFORM = {"androidMain": "android", "jvmMain": "desktop", "iosMain": "ios", "wasmJsMain": "web"}


def dependency_modules(project: Path, kmp: bool) -> list[tuple[str, Path]]:
    """ライブラリを足せる module。KMP は commonMain の dependencies があるもの、そうでなければ Android アプリの module。"""
    out = []
    for f in gradle_files(project):
        if f.parent == project:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        ok = source_set_deps("commonMain").search(text) if kmp else (TOP_DEPS.search(text) and any(re.search(x, text) for x in ANDROID_APP))
        if ok:
            out.append((":" + ":".join(f.parent.relative_to(project).parts), f))
    return out


def indent_of_line_at(text: str, pos: int) -> str:
    line = text[text.rfind("\n", 0, pos) + 1 : pos]
    return line[: len(line) - len(line.lstrip())]


def insert_in_block(text: str, m: re.Match, body: str) -> str:
    """開き括弧の行 (m) のブロックの最後 (閉じ括弧の行の前) に、その行より 1 段深く body を入れる。
    plugins { } は書いた順に適用されるので、後ろに足す (Kotlin の plugin より前に置くと落ちる plugin がある)。"""
    indent = indent_of_line_at(text, m.end()) + "    "
    lines = "".join(f"{indent}{b}\n" if b else "\n" for b in body.splitlines())
    depth, i = 1, m.end()
    while depth and i < len(text) - 1:
        i += 1
        depth += {"{": 1, "}": -1}.get(text[i], 0)
    if depth:
        fail("build ファイルの括弧が閉じていない", f"{m.group(0).strip()} の閉じ括弧が見つからない", "build ファイルを直してから再実行する")
    close = text.rfind("\n", 0, i) + 1  # 閉じ括弧の行の頭
    if text[close:i].strip():
        # 閉じ括弧の前に中身がある (1 行のブロック) なら、閉じ括弧の前で改行する
        return text[:i] + "\n" + lines + indent_of_line_at(text, m.end()) + text[i:]
    return text[:close] + lines + text[close:]


def block_text(text: str, m: re.Match) -> str:
    depth, i = 1, m.end()
    while depth and i < len(text) - 1:
        i += 1
        depth += {"{": 1, "}": -1}.get(text[i], 0)
    return text[m.end() : i]


def source_set_text(text: str, kmp: bool, source_set: str) -> str:
    """依存が既にあるかを見る範囲。KMP はその source set のブロック (無ければ空)、そうでなければ build ファイル全体。"""
    if not kmp:
        return text
    if re.search(r"\bjvm\(\s*\"desktop\"\s*\)", text) and source_set == "jvmMain":
        source_set = "desktopMain"
    m = source_set_deps(source_set).search(text)
    return block_text(text, m) if m else ""


def uses(text: str, acc: str, module: str) -> bool:
    return bool(re.search(re.escape(acc) + r"(?![\w.])", text)) or module + ":" in text


def add_dependency(text: str, kmp: bool, source_set: str, line: str) -> tuple[str, str] | None:
    """依存 1 行を足した text と、足した場所。足せない (KMP で sourceSets { が無い) ときは None。"""
    if not kmp:
        conf = "testImplementation" if source_set.endswith("Test") else "implementation"
        return insert_in_block(text, TOP_DEPS.search(text), f"{conf}({line})"), "dependencies"  # type: ignore[arg-type]
    if re.search(r"\bjvm\(\s*\"desktop\"\s*\)", text) and source_set == "jvmMain":
        source_set = "desktopMain"  # 古い wizard は jvm("desktop")
    m = source_set_deps(source_set).search(text)
    if m:
        return insert_in_block(text, m, f"implementation({line})"), f"{source_set}.dependencies"
    ss = re.search(r"^[ \t]*sourceSets\s*\{[ \t]*$", text, re.M)
    if ss is None:
        return None
    return insert_in_block(text, ss, f"{source_set}.dependencies {{\n    implementation({line})\n}}"), f"{source_set}.dependencies (作った)"


def add_plugin(text: str, line: str) -> str | None:
    m = PLUGINS_BLOCK.search(text)
    return insert_in_block(text, m, line) if m else None


def android_min_sdk(project: Path) -> int | None:
    texts = [read_toml(project) or ""] + [f.read_text(encoding="utf-8", errors="replace") for f in gradle_files(project)]
    found = [int(x) for t in texts for x in re.findall(r'minSdk\w*\s*=\s*"?(\d+)"?', t, re.I)]
    return min(found) if found else None


def desugaring_enabled(project: Path) -> bool:
    return any(re.search(r"isCoreLibraryDesugaringEnabled\s*=\s*true", code_of(f)) for f in gradle_files(project))


def pick_module(project: Path, kmp: bool, module: str | None, entry_id: str) -> tuple[str, Path]:
    mods = dependency_modules(project, kmp)
    where = "commonMain の dependencies { }" if kmp else "Android アプリの module の dependencies { }"
    if module:
        mods = [x for x in mods if x[0] == module]
        if not mods:
            fail(f"--module {module} に {where} が無い", f"{entry_id} を足す場所が見つからない", f"{where} がある module を渡す (例: --module :composeApp)")
    if not mods:
        fail(f"library {entry_id} を足す module が無い", f"{where} が 1 行で書かれた build ファイルが見つからない", f"足したい module の build.gradle.kts に {where} を作ってから --module で渡す")
    if len(mods) > 1:
        fail(
            f"library {entry_id} を足す module の候補が {len(mods)} つある",
            f"候補: {', '.join(x[0] for x in mods)}",
            "アプリのコードがある module (例: :composeApp。共有の :shared があればそちら) をユーザーと決め、--module で渡して再実行する",
            code=4,
        )
    return mods[0]


def install_library(project: Path, entry: dict, module: str | None, target: tuple[str, Path] | None = None) -> dict:
    """target は足す先の (module 名, build ファイル) が決まっているとき (Konsist のテストの module) に渡す。"""
    proj = detect_project(project)
    toml_path = project / TOML_REL
    toml = read_toml(project)
    if toml is None:
        fail(
            f"library {entry['id']} を入れられない",
            f"{TOML_REL} (Gradle の version catalog) が無い",
            "KMP wizard / Android Studio の雛形は version catalog を使う。gradle/libs.versions.toml を作ってから再実行する",
        )
    done: list[str] = []
    todo: list[str] = []

    # 1. [versions]
    versions: dict[str, str] = {}
    for key, spec in entry.get("versions", {}).items():
        if toml_has_key(toml, "versions", key):  # type: ignore[arg-type]
            continue
        if spec.get("existing"):
            fail(f"{TOML_REL} の [versions] に {key} が無い", f"{entry['id']} は {key} の版に合わせる", f"[versions] に {key} = \"<版>\" を書いてから再実行する")
        versions[key] = latest_stable(spec["latestOf"], spec.get("repo", "central"), spec.get("prerelease", False))
        toml = insert_toml_line(toml, "versions", f'{key} = "{versions[key]}"')  # type: ignore[arg-type]
        done.append(f"[versions] {key} = {versions[key]}")

    # 2. [libraries] / [plugins]
    def alias_free(section: str, alias: str, what: str) -> None:
        if toml_has_key(toml, section, alias):  # type: ignore[arg-type]
            fail(f"{TOML_REL} の [{section}] に別のものを指す {alias} がある", f"{what} を {alias} という名前で足せない", f"{TOML_REL} の {alias} を確かめて直し、再実行する")

    def wanted(a: dict) -> bool:
        if "compose" in a.get("requires", []) and not proj["compose"]:
            return False
        if a.get("configuration"):
            return True
        ss = a.get("sourceSet", "commonMain")
        plat = SOURCE_SET_PLATFORM.get(ss)
        if plat and plat not in proj["platforms"]:
            return False
        return proj["kmp"] or ss not in ("iosMain", "wasmJsMain")

    artifacts = [a for a in entry.get("artifacts", []) if wanted(a)]
    lib_alias: dict[str, str] = {}
    for a in artifacts:
        found = toml_library_alias(toml, a["module"])  # type: ignore[arg-type]
        if found is None:
            alias_free("libraries", a["alias"], a["module"])
            toml = insert_toml_line(toml, "libraries", f'{a["alias"]} = {{ module = "{a["module"]}", version.ref = "{a["version"]}" }}')  # type: ignore[arg-type]
            done.append(f"[libraries] {a['alias']}")
            found = a["alias"]
        lib_alias[a["module"]] = found
    plugin_alias: dict[str, str] = {}
    for pl in entry.get("plugins", []):
        found = toml_plugin_alias(toml, pl["id"])  # type: ignore[arg-type]
        if found is None:
            alias_free("plugins", pl["alias"], pl["id"])
            toml = insert_toml_line(toml, "plugins", f'{pl["alias"]} = {{ id = "{pl["id"]}", version.ref = "{pl["version"]}" }}')  # type: ignore[arg-type]
            done.append(f"[plugins] {pl['alias']}")
            found = pl["alias"]
        plugin_alias[pl["id"]] = found
    toml_path.write_text(toml, encoding="utf-8")  # type: ignore[arg-type]

    # 3. build ファイル
    name, f = target or pick_module(project, proj["kmp"], module, entry["id"])
    text = f.read_text(encoding="utf-8")
    for pl in entry.get("plugins", []):
        acc = accessor(plugin_alias[pl["id"]], plugin=True)
        root = project / "build.gradle.kts"
        if root.exists() and acc not in root.read_text(encoding="utf-8"):
            new = add_plugin(root.read_text(encoding="utf-8"), f"alias({acc}) apply false")
            if new:
                root.write_text(new, encoding="utf-8")
                done.append(f"build.gradle.kts に alias({acc}) apply false")
        if re.search(re.escape(acc) + r"\s*\)(?!\s*apply\s+false)", text) or re.search(rf'id\(\s*"{re.escape(pl["id"])}"', text):
            continue
        new = add_plugin(text, f"alias({acc})")
        if new is None:
            todo.append(f"{f.relative_to(project)} の plugins {{ }} に alias({acc}) を足す (plugins ブロックが見つからなかった)")
            continue
        text = new
        done.append(f"{f.relative_to(project)} の plugins に alias({acc})")
    for a in artifacts:
        acc = accessor(lib_alias[a["module"]])
        if a.get("configuration"):
            # sourceSets の外の設定 (detektPlugins など) は、build ファイル直下の dependencies { } に足す
            conf = a["configuration"]
            if re.search(rf"{re.escape(conf)}\(\s*{re.escape(acc)}\s*\)", text):
                continue
            m = TOP_DEPS.search(text)
            if m:
                text = insert_in_block(text, m, f"{conf}({acc})")
            else:
                text = text.rstrip("\n") + f"\n\ndependencies {{\n    {conf}({acc})\n}}\n"
            done.append(f"{f.relative_to(project)} の dependencies に {conf}({acc})")
            continue
        ss = a.get("sourceSet", "commonMain")
        if uses(source_set_text(text, proj["kmp"], ss), acc, a["module"]):
            continue
        added = add_dependency(text, proj["kmp"], ss, acc)
        if added is None:
            todo.append(f"{f.relative_to(project)} の {ss} の dependencies に implementation({acc}) を足す (sourceSets {{ }} が見つからなかった)")
            continue
        text, where = added
        done.append(f"{f.relative_to(project)} の {where} に {acc}")
    append = entry.get("moduleAppend")
    if append and not re.search(rf"^{re.escape(append[0])}", text, re.M):
        # 1 行目 (detekt { など) が既にあれば、プロジェクトの設定を尊重して足さない
        text = text.rstrip("\n") + "\n\n" + "\n".join(append) + "\n"
        done.append(f"{f.relative_to(project)} の末尾に {append[0].rstrip(' {')} の設定")
    f.write_text(text, encoding="utf-8")

    for file in entry.get("files", []):
        path = project / file["path"]
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(file["content"]) + "\n", encoding="utf-8")
        done.append(f"{file['path']} を作った")

    below = entry.get("androidDesugaringBelowApi")
    if below and "android" in proj["platforms"] and not desugaring_enabled(project):
        min_sdk = android_min_sdk(project)
        if min_sdk is None or min_sdk < below:
            todo.append(
                f"Android の minSdk が {min_sdk if min_sdk is not None else '(見つからない)'} で {below} 未満なので、core library desugaring を有効にする "
                f"(android の compileOptions に isCoreLibraryDesugaringEnabled = true、dependencies に coreLibraryDesugaring(\"com.android.tools:desugar_jdk_libs:{latest_or_none('com.android.tools:desugar_jdk_libs', 'google') or '<最新>'}\")。"
                "https://developer.android.com/studio/write/java8-support#library-desugaring)"
            )
    todo += entry.get("notes", [])
    return {"id": entry["id"], "result": "installed", "module": name, "done": done, "todo": todo}


# ---------------------------------------------------------------- code (assets の Kotlin のファイルを置く)

WAITING_DO = (
    "katachi skill の setup (:architecture-test を作る) が終わってから、もう一度 install {ids} を実行する (katachi が入っていなければ、先に install katachi)。"
    "katachi を使わないなら decline katachi をしてから実行する (Konsist だけの module を作る)"
)
KONSIST_TEST_MODULE = "konsist-test"


def kotlin_files(root: Path) -> list[Path]:
    found = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS or (d == "build" and "src" in Path(base).parts)]
        found += [Path(base) / f for f in files if f.endswith(".kt")]
    return sorted(found, key=lambda p: (len(p.parts), str(p)))


def find_declaration(project: Path, declares: str) -> Path | None:
    """declares (`val AppJson` など) を行の頭 (修飾子は可) で宣言しているファイル。"""
    keyword, name = declares.split(" ")
    pat = re.compile(rf"^(?:(?:public|internal|private)\s+)?{keyword}\s+{re.escape(name)}\b", re.M)
    return next((f for f in kotlin_files(project) if name in (t := f.read_text(encoding="utf-8", errors="replace")) and pat.search(t)), None)


def code_status(project: Path, entry: dict) -> dict:
    f = find_declaration(project, entry["declares"])
    return {"installed": f is not None, **({"path": str(f)} if f else {})}


def package_of(kt: Path) -> str:
    m = re.search(r"^package\s+([\w.`]+)", kt.read_text(encoding="utf-8", errors="replace"), re.M)
    return m.group(1) if m else ""


def common_package(files: list[Path]) -> str:
    """ファイルの package に共通する頭の部分。1 段 (com だけなど) しか共通しなければ空。"""
    names = [p.split(".") for p in map(package_of, files) if p]
    if not names:
        return ""
    common = names[0]
    for n in names[1:]:
        common = common[: next((i for i, (a, b) in enumerate(zip(common, n)) if a != b), min(len(common), len(n)))]
    return ".".join(common) if len(common) >= 2 else ""


def app_package(project: Path, build: Path | None, override: str | None) -> str:
    """生成するコードの元になる package。--package、module のコードに共通する package、Android の namespace の順。"""
    if override:
        return override
    namespaces = r'^\s*namespace\s*=\s*"([\w.]+)"'
    in_module = [build] if build else []
    for f in in_module:
        if pkg := common_package(kotlin_files(f.parent / "src")):
            return pkg
    for f in [*in_module, *gradle_files(project)]:
        if m := re.search(namespaces, code_of(f), re.M):
            return m.group(1)
    if pkg := common_package(kotlin_files(project)):
        return pkg
    fail("アプリの package が分からない", "Kotlin のコードも Android の namespace も見つからない", "--package com.example.app のように渡して再実行する")
    raise AssertionError


def app_source_dir(build: Path, kmp: bool) -> Path:
    src = build.parent / "src"
    if kmp:
        return src / "commonMain" / "kotlin"
    return next((d for d in (src / "main" / "kotlin", src / "main" / "java") if d.is_dir()), src / "main" / "kotlin")


def write_kotlin(template: str, directory: Path, values: dict[str, str]) -> Path:
    path = directory / Path(template).name
    if path.exists():
        fail(f"{path} が既にある", "同じ名前の別のファイルは上書きしない", "中身を確かめ、名前を変えるか消してから再実行する")
    text = (ASSETS / template).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    directory.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def install_code(catalog: dict, project: Path, entry: dict, module: str | None, package: str | None) -> dict:
    if entry["place"] == "verification":
        return install_verification_code(project, entry, package)
    by_id = {e["id"]: e for e in catalog["entries"]}
    kmp = detect_project(project)["kmp"]
    name, build = pick_module(project, kmp, module, entry["id"])
    done, todo = [], []
    for lib in (by_id[i] for i in entry.get("with", [])):
        # code を置く module から見えないと、コンパイルできない (ほかの module に入っているだけでは足りない)
        if str(build.relative_to(project)) not in library_users(project, lib):
            r = install_library(project, lib, module, target=(name, build))
            done, todo = done + r["done"], todo + r["todo"]
    pkg = f"{app_package(project, build, package)}.{entry['subpackage']}"
    directory = app_source_dir(build, kmp) / Path(*pkg.split("."))
    for file in entry["files"]:
        done.append(f"{write_kotlin(file['template'], directory, {'package': pkg}).relative_to(project)} を作った")
    return {"id": entry["id"], "result": "installed", "module": name, "package": pkg, "done": done, "todo": todo + entry.get("notes", [])}


# ---- AppSerializersModule に登録する serializer


def serializers_file(project: Path) -> Path | None:
    return find_declaration(project, "val AppSerializersModule")


def build_file_of(project: Path, kt: Path) -> Path | None:
    for d in kt.parents:
        if found := next((d / n for n in ("build.gradle.kts", "build.gradle") if (d / n).exists()), None):
            return found
        if d == project:
            return None
    return None


def missing_serializers(catalog: dict, project: Path) -> list[dict]:
    """AppJson と同じ module に入っているのに、AppSerializersModule に登録されていないもの。"""
    f = serializers_file(project)
    build = build_file_of(project, f) if f else None
    if f is None or build is None:
        return []
    by_id = {e["id"]: e for e in catalog["entries"]}
    text = re.sub(r"^import .*$", "", code_of(f), flags=re.M)
    return [
        s
        for e in catalog["entries"]
        for s in e.get("serializers", [])
        if not re.search(rf"\b{s['include']}\b", text) and str(build.relative_to(project)) in library_users(project, by_id[s["library"]])
    ]


def add_import(text: str, name: str) -> str:
    lines = text.splitlines()
    at = [i for i, l in enumerate(lines) if l.startswith("import ")]
    imports = sorted({*(lines[i] for i in at), f"import {name}"})
    return "\n".join([*lines[: at[0]], *imports, *lines[at[-1] + 1 :]]) + "\n"


def sync_serializers(catalog: dict, project: Path) -> dict | None:
    """missing_serializers を AppSerializersModule に足す。足すものが無ければ None。"""
    missing = missing_serializers(catalog, project)
    if not missing:
        return None
    f = serializers_file(project)
    build = build_file_of(project, f)  # type: ignore[arg-type]
    done, todo = [], []
    for s in missing:
        text = f.read_text(encoding="utf-8")  # type: ignore[union-attr]
        block = re.search(r"^val AppSerializersModule[^{\n]*\{[ \t]*$", text, re.M)
        if block is None or "\nimport " not in text:
            todo.append(f"{f.relative_to(project)} の AppSerializersModule に include({s['include']}) を足す (形が変わっていて script では足せない)")  # type: ignore[union-attr]
            continue
        if s.get("artifact"):
            done += add_artifact_like(project, build, s["artifact"])  # type: ignore[arg-type]
        if s.get("template") and find_declaration(project, f"val {s['include']}") is None:
            created = write_kotlin(s["template"], f.parent, {"package": package_of(f)})  # type: ignore[union-attr,arg-type]
            done.append(f"{created.relative_to(project)} を作った")
        text = insert_in_block(text, block, f"include({s['include']})")
        f.write_text(add_import(text, s["import"]) if s.get("import") else text, encoding="utf-8")  # type: ignore[union-attr]
        done.append(f"{f.relative_to(project)} に include({s['include']})")  # type: ignore[union-attr]
    return {"id": "app-json", "result": "serializers-added", "done": done, "todo": todo}


def add_artifact_like(project: Path, build: Path, artifact: dict) -> list[str]:
    """artifact を、versionOf の library と同じ版の書き方で version catalog に足し、build の commonMain に入れる。"""
    toml = read_toml(project) or ""
    done = []
    alias = toml_library_alias(toml, artifact["module"])
    if alias is None:
        base = dict(toml_entries(toml, "libraries")).get(toml_library_alias(toml, artifact["versionOf"]) or "", "")
        version = re.search(r'version(?:\.ref)?\s*=\s*(?:"[^"]+"|\{[^}]*\})', base)
        short = re.match(r'"[^":]+:[^":]+:([^"]+)"', base)
        suffix = f", {version.group(0)}" if version else f', version = "{short.group(1)}"' if short else ""
        alias = artifact["alias"]
        toml = insert_toml_line(toml, "libraries", f'{alias} = {{ module = "{artifact["module"]}"{suffix} }}')
        (project / TOML_REL).write_text(toml, encoding="utf-8")
        done.append(f"[libraries] {alias}")
    kmp = detect_project(project)["kmp"]
    text = build.read_text(encoding="utf-8")
    if not uses(source_set_text(text, kmp, "commonMain"), accessor(alias), artifact["module"]):
        added = add_dependency(text, kmp, "commonMain", accessor(alias))
        if added is None:
            fail(f"{build.relative_to(project)} に {alias} を足せない", "commonMain の dependencies { } が見つからない", f"implementation({accessor(alias)}) を手で足してから再実行する")
        build.write_text(added[0], encoding="utf-8")  # type: ignore[index]
        done.append(f"{build.relative_to(project)} の {added[1]} に {accessor(alias)}")  # type: ignore[index]
    return done


# ---- Konsist のテストの module (katachi の :architecture-test など)


def verification_module(project: Path) -> dict | None:
    """katachi か Konsist を使っている module。katachi を先に選ぶ (sample など複数あれば浅いもの)。"""
    toml = read_toml(project) or ""
    katachi = plugin_patterns(toml, "me.tbsten.katachi")
    konsist = [p for m in ("com.lemonappdev:konsist", "me.tbsten.katachi:katachi-konsist") for p in module_patterns(toml, m)]
    builds = sorted((f for f in gradle_files(project) if f.parent != project), key=lambda f: len(f.parts))
    found = [(any(re.search(p, code_of(f)) for p in katachi), any(re.search(p, code_of(f)) for p in konsist), f) for f in builds]
    hit = next((x for x in found if x[0]), None) or next((x for x in found if x[1]), None)
    if hit is None:
        return None
    build = hit[2]
    return {"name": ":" + ":".join(build.parent.relative_to(project).parts), "build": build, "konsist": hit[1]}


def verification_test_file(build: Path) -> Path | None:
    """その module で katachi か Konsist を使っている、いちばん浅いテスト。隣に置けば package と katachi の Role が合う。"""
    pat = re.compile(r"^import (me\.tbsten\.katachi\.check|com\.lemonappdev\.konsist)\b", re.M)
    tests = [f for f in kotlin_files(build.parent / "src") if pat.search(f.read_text(encoding="utf-8", errors="replace"))]
    return next((f for f in tests if re.search(r"(Test|Spec)\.kt$", f.name)), None)


def waits_for_katachi(project: Path) -> bool:
    return verification_module(project) is None and "katachi" not in load_state(project)["declined"]


def waiting_result(entry: dict) -> dict:
    return {
        "id": entry["id"],
        "result": "waiting",
        "waitingFor": "katachi",
        "why": "Konsist のテストは katachi が作る :architecture-test に置く。その module がまだ無い",
    }


def install_konsist(project: Path, entry: dict) -> dict:
    vm = verification_module(project)
    done = [] if vm else create_konsist_module(project)
    vm = vm or {"name": f":{KONSIST_TEST_MODULE}", "build": project / KONSIST_TEST_MODULE / "build.gradle.kts"}
    r = install_library(project, entry, None, target=(vm["name"], vm["build"]))
    return {**r, "done": done + r["done"]}


def create_konsist_module(project: Path) -> list[str]:
    settings = next((project / n for n in ("settings.gradle.kts", "settings.gradle") if (project / n).exists()), None)
    if settings is None:
        fail("Konsist のテストの module を作れない", "settings.gradle(.kts) が無い", "Gradle の root で --project を渡しているかを確かめる")
    build = project / KONSIST_TEST_MODULE / "build.gradle.kts"
    if build.parent.exists():
        fail(f"{KONSIST_TEST_MODULE}/ が既にある", "中身の分からないディレクトリには書かない", "中身を確かめ、名前を変えるか消してから再実行する")
    build.parent.mkdir()
    text = (ASSETS / "konsist" / "build.gradle.kts").read_text(encoding="utf-8")
    build.write_text(text.replace("{{kotlinPlugin}}", kotlin_jvm_plugin(project)), encoding="utf-8")
    line = f'include(":{KONSIST_TEST_MODULE}")'
    settings.write_text(settings.read_text(encoding="utf-8").rstrip("\n") + f"\n{line}\n", encoding="utf-8")  # type: ignore[union-attr]
    return [f"{build.relative_to(project)} を作った", f"{settings.name} に {line}"]  # type: ignore[union-attr]


def catalog_version(toml: str, value: str) -> str:
    """[libraries] / [plugins] の 1 行の値が指す版 (version.ref は [versions] を引く)。分からなければ空。"""
    ref = re.search(r'version\.ref\s*=\s*"([^"]+)"', value)
    text = dict(toml_entries(toml, "versions")).get(ref.group(1), "") if ref else value
    version = re.search(r'"([^":]+)"\s*\}?\s*$', text) or re.search(r':([^":]+)"', text)
    return version.group(1) if version else ""


def kotlin_jvm_plugin(project: Path) -> str:
    """root の build ファイルか build のコードが Kotlin の plugin を読み込んでいれば版を書かない (書くと二重の指定で落ちる)。"""
    toml = read_toml(project) or ""
    loaded = [f for f in gradle_files(project) if f.parent == project or f.relative_to(project).parts[0] in ("buildSrc", "build-logic")]
    # AGP 9 以降は Kotlin の plugin を自分で読み込む
    brings_kotlin = [
        a
        for a, v in toml_entries(toml, "plugins")
        if re.search(r'"org\.jetbrains\.kotlin[.:]', v) or (re.search(r'"com\.android\.', v) and version_key(catalog_version(toml, v)) >= (9,))
    ]
    aliases = [accessor(a, plugin=True) for a in brings_kotlin]
    pats = [r'\bkotlin\(\s*"', r"org\.jetbrains\.kotlin", r"kotlin-gradle-plugin", *(re.escape(a) + r"(?![\w.])" for a in aliases)]
    if any(re.search(p, code_of(f)) for f in loaded for p in pats):
        return 'kotlin("jvm")'
    version = catalog_version(toml, 'version.ref = "kotlin"')
    if not version:
        fail("Kotlin の版が分からない", f"{TOML_REL} の [versions] に kotlin が無い", '[versions] に kotlin = "<版>" を書いてから再実行する')
    return f'kotlin("jvm") version "{version}"'


def install_verification_code(project: Path, entry: dict, package: str | None) -> dict:
    vm = verification_module(project)
    if vm is None:
        fail(f"{entry['id']} を置く module が無い", "Konsist を使う module が見つからない", "先に install konsist を実行する")
    build = vm["build"]  # type: ignore[index]
    sibling = verification_test_file(build)
    if sibling:
        directory, pkg = sibling.parent, package_of(sibling)
        near = sibling.read_text(encoding="utf-8")
    else:
        pkg = f"{app_package(project, None, package)}.architecture"
        kmp = any(re.search(x, code_of(build)) for x in KMP_PATTERNS)
        directory = build.parent / "src" / ("jvmTest" if kmp else "test") / "kotlin" / Path(*pkg.split("."))
        near = code_of(build)
    done = []
    for file in entry["files"]:
        values = {"package": pkg, **test_class(Path(file["template"]).stem, file["test"], near)}
        done.append(f"{write_kotlin(file['template'], directory, values).relative_to(project)} を作った")
    todo = [f"./gradlew {vm['name']}:test を回す", *entry.get("notes", [])]  # type: ignore[index]
    return {"id": entry["id"], "result": "installed", "module": vm["name"], "package": pkg, "done": done, "todo": todo}  # type: ignore[index]


def test_class(name: str, test: dict, near: str) -> dict[str, str]:
    """near (隣のテスト、無ければ build ファイル) に合わせた書き方のテストのクラス。kotest は FunSpec か FreeSpec、ほかは JUnit 5。"""
    if "kotest" in near:
        spec, case = ("FunSpec", f'test("{test["name"]}")') if "FunSpec" in near else ("FreeSpec", f'"{test["name"]}"')
        body = f"class {name} : {spec}({{\n    {case} {{\n        {test['call']}\n    }}\n}})"
        return {"testImport": f"import io.kotest.core.spec.style.{spec}", "testClass": body}
    body = f'class {name} {{\n    @Test\n    fun `{test["name"]}`() {{\n        {test["call"]}\n    }}\n}}'
    return {"testImport": "import org.junit.jupiter.api.Test", "testClass": body}


# ---------------------------------------------------------------- cli (端末に入れるコマンド)


def cli_status(entry: dict, online: bool = True) -> dict:
    """skill が使うコマンドが端末に入っていて最新か。problem が無ければ問題なし。"""
    cli = entry["cli"]
    latest = latest_or_none(cli["latestOf"], cli.get("repo", "central")) if online else None
    status = {"id": entry["id"], "command": cli["command"], "version": None, "latest": latest}
    ask = "端末に入れるコマンドなので、ユーザーに実行してもらう (頼まれたら代わりに実行してよい)"
    path = shutil.which(cli["command"])
    if path is None:
        return {**status, "problem": "missing", "fix": cli["install"], "docs": cli["docs"], "ask": ask}
    if not online:  # 最新と比べられないので、版も見ない (初回の起動は依存を取りに行くことがある)
        return status
    try:
        r = subprocess.run([path, "--version"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "180 秒で終わらなかった"
    m = re.search(rf"^{re.escape(cli['command'])} v?(\d+(?:\.\d+)+\S*)", out, re.M)
    if m is None:
        return {**status, "problem": "broken", "why": out.strip()[-400:], "fix": f"{cli['command']} --version が通るように直す", "docs": cli["docs"], "ask": ask}
    status["version"] = m.group(1)
    if latest and version_key(m.group(1)) < version_key(latest):
        return {**status, "problem": "outdated", "fix": cli["upgrade"], "docs": cli["docs"], "ask": ask}
    return status


def cli_statuses(entries: list[dict], online: bool = True) -> list[dict]:
    """entries のうち端末のコマンドを使うものの状態。CI には入れないので見ない。"""
    return [] if os.environ.get("CI") else [cli_status(e, online) for e in entries if e.get("cli")]


def cli_steps(statuses: list[dict]) -> list[dict]:
    return [{"id": f"{c['command']} (CLI)", "do": f"{c['fix']} を実行する。{c['ask']}", "docs": c["docs"]} for c in statuses if c.get("problem")]


def with_dependencies(catalog: dict, entries: list[dict]) -> list[dict]:
    """with (一緒に要る library / code) を、使う側より先に並べて足す。"""
    by_id = {e["id"]: e for e in catalog["entries"]}
    out: list[dict] = []

    def visit(e: dict) -> None:
        for dep in e.get("with", []):
            visit(by_id[dep])
        if e not in out:
            out.append(e)

    for e in entries:
        visit(e)
    return out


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
        needs_declined = [d["id"] for d in with_dependencies(catalog, [e]) if d is not e and d["id"] in state["declined"]]
        if ok and needs_declined:
            ok, why = False, f"一緒に要る {', '.join(needs_declined)} を断っている"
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


PLAN_NEXT = (
    "platform (addPlatforms は why を理由に添えて足すことを勧める) と、入れる部品 (preselect が true のものを選んだ状態の一覧、on-demand は別に) を"
    "ユーザーに見せて決めてもらう。依頼に答えが書いてあるものは聞き直さない。"
    "答えが要るのに聞けないとき (ユーザーが不在など) は、platforms / decline / install を実行せず、ファイルを変えないまま質問で終える"
)


def cmd_plan(args: argparse.Namespace) -> None:
    emit({**build_plan(load_catalog(), args.project, split(args.platforms)), "next": PLAN_NEXT})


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
        fail(f"rule {rule_id} を入れられない", fetch_why(url), "ネットワークを確かめて再実行する")
    r = subprocess.run(["bash", "-s", "--", rule_id], input=script, cwd=project, capture_output=True, text=True)
    if r.returncode != 0:
        fail(f"rule {rule_id} の install が失敗した", (r.stderr or r.stdout).strip()[-800:], "出力を見て直し、再実行する")


def install_skill(gh: str, catalog: dict, project: Path, entry: dict, force: bool) -> None:
    name = entry["id"]
    source = [entry.get("repo", catalog["repo"]), entry.get("path", f"skills/{name}")]
    cmd = [gh, "skill", "install", *source, "--agent", "claude-code", "--scope", "project"]
    if force:
        cmd.append("--force")
    r = run(cmd, project)
    if r.returncode != 0:
        fail(f"skill {name} の install が失敗した", (r.stderr or r.stdout).strip()[-800:], "出力を見て直し、再実行する")


def in_module(project: Path, entry: dict, module: str) -> bool:
    """entry (library) を module で使っているか。Konsist は入れる module が決まっているので、--module を見ない。"""
    if entry.get("place") == "verification":
        return True
    _, build = pick_module(project, detect_project(project)["kmp"], module, entry["id"])
    return str(build.relative_to(project)) in library_users(project, entry)


def cmd_install(args: argparse.Namespace) -> None:
    catalog = load_catalog()
    project = args.project
    require_git(project)
    ids = list(args.ids)
    if args.preselect:  # plan の preselect が true の部品を全部 (ID を並べ直さなくて済むように)
        plan = build_plan(catalog, project, [])
        ids += [x["id"] for x in plan["entries"] if x["preselect"] and x["id"] not in ids]
    if not ids:
        fail("入れる部品が無い", "ID も --preselect も指定されていない", "install <ID...> か install --preselect")
    entries = with_dependencies(catalog, find_entries(catalog, ids))
    gh = require_gh() if any(e["kind"] == "skill" for e in entries) else ""
    state = load_state(project)
    results: list[dict] = []
    waiting: list[dict] = []
    asked = [e["id"] for e in with_dependencies(catalog, find_entries(catalog, args.ids))]
    for e in entries:
        st = entry_status(project, e)
        # ほかの module には入っていても、--module で名指しされた module で使っていなければ足す
        add_to_module = args.module and e["id"] in asked and e["kind"] == "library" and not in_module(project, e, args.module)
        if st["installed"] and not st.get("renamed") and not add_to_module:
            results.append({"id": e["id"], "result": "already-installed"})
        elif e.get("place") == "verification" and waits_for_katachi(project):
            waiting.append(e)
            results.append(waiting_result(e))
        elif e["kind"] == "library":
            results.append(install_konsist(project, e) if e.get("place") == "verification" else install_library(project, e, args.module))
        elif e["kind"] == "code":
            results.append(install_code(catalog, project, e, args.module, args.package))
        elif e["kind"] == "skill":
            install_skill(gh, catalog, project, e, force=False)
            results.append({"id": e["id"], "result": "installed", **({"oldPath": st["path"]} if st.get("renamed") else {})})
        else:
            install_rule(catalog, project, e["id"])
            results.append({"id": e["id"], "result": "installed"})
        state["selected"].append(e["id"])
        state["declined"] = [d for d in state["declined"] if d != e["id"]]
    if synced := sync_serializers(catalog, project):
        results.append(synced)
    save_state(project, state)
    clis = cli_statuses(entries)
    steps = cli_steps(clis) + next_steps([e for e in entries if e["kind"] != "rule"], waiting)
    emit({"results": results, **({"cli": clis} if clis else {}), "next": steps})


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
                install_skill(gh, catalog, project, e, force=True)
                if st.get("renamed"):  # 記録の旧名を新しい ID に置き換える (旧名のディレクトリはユーザーに確かめてから消す)
                    state = load_state(project)
                    state["selected"] = list(dict.fromkeys(e["id"] if x == st["name"] else x for x in state["selected"]))
                    if e["id"] not in state["selected"]:
                        state["selected"].append(e["id"])
                    save_state(project, state)
                results.append(
                    {
                        "id": e["id"],
                        "result": "reinstalled",
                        **(
                            {
                                "oldPath": st["path"],
                                "ask": "oldPath (旧名のディレクトリ) を消してよいかをユーザーに確かめる。答えをもらうまで消さない。聞けないときは残したまま、最後の返事で聞く",
                            }
                            if st.get("renamed")
                            else {}
                        ),
                    }
                )
                continue
            r = run([gh, "skill", "update", "--all", st["name"]], project)
            if r.returncode != 0:
                fail(f"skill {e['id']} の update が失敗した", (r.stderr or r.stdout).strip()[-800:], "出力を見て直し、再実行する")
            results.append({"id": e["id"], "result": "updated"})
    for e in entries:
        if e["kind"] == "rule":
            install_rule(catalog, project, e["id"])
            results.append({"id": e["id"], "result": "reinstalled"})
        if e["kind"] == "library":
            results.append({"id": e["id"], "result": "skipped", "why": "ライブラリの版は Renovate / Dependabot など依存の更新の仕組みに任せる"})
        if e["kind"] == "code":
            results.append({"id": e["id"], "result": "skipped", "why": "置いたあとはプロジェクトのコードなので、script では上書きしない"})
    clis = cli_statuses(entries)
    emit({"results": results, **({"cli": clis} if clis else {}), "next": cli_steps(clis) + [next_step(e) for e in entries if e["kind"] == "skill"]})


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

    missing, waiting, renamed, installed_skills, rule_ids, untracked = [], [], [], [], [], []
    old_paths: list[dict] = []
    for e in catalog["entries"]:
        st = entry_status(project, e)
        if e["id"] in state["selected"] and not st["installed"]:
            (waiting if e.get("place") == "verification" and waits_for_katachi(project) else missing).append(e["id"])
        if st.get("renamed"):
            renamed.append({"id": e["id"], "oldPath": st["path"]})
        elif st["installed"] and e["kind"] == "skill":
            # 新名を入れたあとに残っている旧名のディレクトリ (消すのはユーザーに確かめてから)
            for old_name in e.get("renamedFrom", []):
                old = installed_skill(project, [old_name])
                if old is not None:
                    old_paths.append({"id": e["id"], "oldPath": old["path"]})
        if st["installed"] and e["kind"] == "skill" and st.get("tracked") and not st.get("renamed"):
            installed_skills.append(st["name"])
        if st["installed"] and e["kind"] == "skill" and not st.get("tracked") and not st.get("renamed"):
            untracked.append(e["id"])
        if st["installed"] and e["kind"] == "rule":
            rule_ids.append(e["id"])

    self_inst = installed_skill(project, [SELF_NAME])
    updates: list[str] = []
    drift: list[str] = []
    unchecked: list[str] = []
    offline_reason = None
    if args.offline:
        offline_reason = "--offline"
    elif not gh_info()["ok"]:
        offline_reason = gh_info()["reason"]
    else:
        names = installed_skills + ([SELF_NAME] if self_inst and self_inst["tracked"] else [])
        updates = gh_updates(project, names)
        drifts = {r: rule_drift(catalog, project, r) for r in rule_ids}
        drift = [r for r, d in drifts.items() if d]
        unchecked = [r for r, d in drifts.items() if d is None]

    new_entries = [
        {"id": x["id"], "default": x["default"], "summary": x["summary"]}
        for x in plan["entries"]
        if x["applicable"]
        and x["id"] not in state["selected"]
        and x["id"] not in state["declined"]
        and not x["installed"]
        and x["default"] in ("always", "recommended")
    ]
    uses_cli = [
        e
        for e in catalog["entries"]
        if e.get("cli") and e["id"] not in state["declined"] and (e["id"] in state["selected"] or entry_status(project, e)["installed"])
    ]
    clis = [c for c in cli_statuses(uses_cli, online=not args.offline) if c.get("problem")]
    platform_gap = [p for p in detect_project(project)["platforms"] if p not in state["platforms"]] if state["platforms"] else []

    report = {
        "selfUpdate": SELF_NAME in updates,
        "updates": [u for u in updates if u != SELF_NAME],
        "rulesChanged": drift,
        "rulesUnchecked": unchecked,
        "skillsUnchecked": untracked,
        "cli": clis,
        "renamed": renamed,
        "oldPaths": old_paths,
        "missing": missing,
        "waiting": waiting,
        "serializersMissing": [s["include"] for s in missing_serializers(catalog, project)],
        "newEntries": new_entries,
        "addPlatforms": plan["addPlatforms"],
        "platformsNotRecorded": platform_gap,
        "gaps": plan["gaps"],
        "online": offline_reason is None,
        **({"offlineReason": offline_reason} if offline_reason else {}),
        "stateFile": str(state_path(project)) if state_path(project).exists() else None,
    }
    # 項目ごとに、やってよいことと聞くことを出力に書く (中身のある項目だけ)。guide の表と同じ内容
    hints = {
        "updates": "update <ID...> で最新にする",
        "rulesChanged": "手で直した行かもしれない。update は repo の最新で上書きするので、ユーザーに確かめるまで実行しない。聞けないときは変えずに、最後の返事で差分があると伝えて聞く",
        "renamed": "update <ID...> で新名を入れる。oldPath はユーザーに確かめるまで消さない。聞けないときは残したまま、最後の返事で聞く",
        "rulesUnchecked": "repo の最新を取得できず、差分の有無を確かめられていない。確かめられていないと伝え、あとで verify をやり直す",
        "oldPaths": "新名の skill は入っていて、旧名のディレクトリが残っている。消してよいかをユーザーに確かめる。聞けないときは残したまま、最後の返事で聞く",
        "skillsUnchecked": "gh skill で入れたものでなく、最新かどうかを確かめられない。そう伝え、update <ID...> で入れ直して最新にするか (手で直した所は消える) をユーザーに聞く",
        "cli": "fix のコマンドで入れる / 最新にする。端末に入れるものなので、ユーザーに実行してもらう (頼まれたら代わりに実行してよい)",
        "missing": "install <ID...> で入れ直す",
        "waiting": WAITING_DO.format(ids=" ".join(waiting)),
        "serializersMissing": "install app-json を実行すると、AppSerializersModule に足りない登録が足される",
        "newEntries": "入れるか断るかをユーザーに聞く。聞けないときは install も decline もせず、最後の返事で聞く",
        "addPlatforms": "why を理由に添えて足すことを勧め、ユーザーに聞く",
    }
    report["next"] = {k: v for k, v in hints.items() if report[k]}
    actions = sum(
        len(report[k])
        for k in ("updates", "rulesChanged", "rulesUnchecked", "cli", "renamed", "oldPaths", "missing", "waiting", "serializersMissing", "newEntries", "addPlatforms")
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
    i = add("install", cmd_install)
    i.add_argument("ids", nargs="*")
    i.add_argument("--preselect", action="store_true", help="plan の preselect が true の部品を全部入れる (platforms を記録したあとに使う)")
    i.add_argument("--module", help="library / code を足す Gradle module (例: :composeApp)。候補が 2 つ以上のときに要る。ほかの module に入っている library も、指定した module に足す")
    i.add_argument("--package", help="code を置く package の元 (例: com.example.app)。省くと module のコードか Android の namespace から決める")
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
