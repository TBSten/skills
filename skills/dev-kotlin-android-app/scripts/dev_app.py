#!/usr/bin/env python3
"""dev-kotlin-android-app の決定的な作業をまとめた script。

AI はこの script を読解・書き換え・再実装せず、そのまま実行する。

usage:
  dev_app.py inspect   [--project DIR]
      プロジェクトの状態 (KMP か・Compose か・platform・入っている skill / rule・記録) を JSON で出す
  dev_app.py plan      [--project DIR] [--platforms android,desktop,web]
      platform の勧めと、入れる部品の案 (default: always / recommended / on-demand) を JSON で出す
  dev_app.py install   [--project DIR] [--module :composeApp] ID...
      skill を gh skill install で、rule を rules/install.sh で入れ、記録に selected として残す (入っていれば飛ばす)
      library は最新の安定版を gradle/libs.versions.toml に書き、module の plugins と source set ごとの dependencies
      (KMP でなければ dependencies) に足す。with に書いた library も先に入れる。候補の module が 2 つ以上なら --module で選ぶ
  dev_app.py update    [--project DIR] ID...
      入っている skill を gh skill update で、rule を入れ直して最新にする。self はこの skill 自身 (catalog を含む)
      library の版は上げない (Renovate / Dependabot など依存の更新の仕組みに任せる)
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
import time
import urllib.error
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
BASE_PATH = SKILL_DIR / "assets" / "base.json"
CATALOG_PATH = SKILL_DIR / "assets" / "catalog.json"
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
    if entry["kind"] == "library":
        return library_status(project, entry)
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


def library_users(project: Path, entry: dict) -> list[str]:
    """ライブラリを使っている build ファイル (version catalog 経由か、座標・plugin ID の直書き)。"""
    toml = read_toml(project) or ""
    kind, item = primary(entry)
    if kind == "artifact":
        alias = toml_library_alias(toml, item["module"])
        pats = [re.escape(item["module"]) + ":"] + ([re.escape(accessor(alias)) + r"(?![\w.])"] if alias else [])
    else:
        alias = toml_plugin_alias(toml, item["id"])
        pats = [rf'id\(\s*"{re.escape(item["id"])}"\s*\)(?!.*apply\s+false)']
        pats += [re.escape(accessor(alias, plugin=True)) + r"\s*\)(?!\s*apply\s+false)"] if alias else []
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
    return max(versions, key=lambda v: tuple(int(x) for x in v.split(".")))


def latest_or_placeholder(coordinate: str, repo: str) -> str:
    """todo の文に入れる最新の安定版。調べられなければ <最新> のまま返す (todo は止めずに出す)。"""
    group, name = coordinate.split(":")
    path = f"{group.replace('.', '/')}/{name}"
    xml = next((x for x in (fetch_text(u.format(path=path)) for u in MAVEN_METADATA[repo]) if x is not None), "")
    versions = [v for v in re.findall(r"<version>([^<]+)</version>", xml) if re.fullmatch(r"\d+(\.\d+)*", v)]
    return max(versions, key=lambda v: tuple(int(x) for x in v.split("."))) if versions else "<最新>"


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


def install_library(project: Path, entry: dict, module: str | None) -> dict:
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
    name, f = pick_module(project, proj["kmp"], module, entry["id"])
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
                f"(android の compileOptions に isCoreLibraryDesugaringEnabled = true、dependencies に coreLibraryDesugaring(\"com.android.tools:desugar_jdk_libs:{latest_or_placeholder('com.android.tools:desugar_jdk_libs', 'google')}\")。"
                "https://developer.android.com/studio/write/java8-support#library-desugaring)"
            )
    todo += entry.get("notes", [])
    return {"id": entry["id"], "result": "installed", "module": name, "done": done, "todo": todo}


def with_dependencies(catalog: dict, entries: list[dict]) -> list[dict]:
    """library の with (一緒に要る library) を、使う側より先に並べて足す。"""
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
    ids = list(args.ids)
    if args.preselect:  # plan の preselect が true の部品を全部 (ID を並べ直さなくて済むように)
        plan = build_plan(catalog, project, [])
        ids += [x["id"] for x in plan["entries"] if x["preselect"] and x["id"] not in ids]
    if not ids:
        fail("入れる部品が無い", "ID も --preselect も指定されていない", "install <ID...> か install --preselect")
    entries = with_dependencies(catalog, find_entries(catalog, ids))
    gh = require_gh() if any(e["kind"] == "skill" for e in entries) else ""
    state = load_state(project)
    results = []
    for e in entries:
        st = entry_status(project, e)
        if st["installed"] and not st.get("renamed"):
            results.append({"id": e["id"], "result": "already-installed"})
        elif e["kind"] == "library":
            results.append(install_library(project, e, args.module))
        elif e["kind"] == "skill":
            install_skill(gh, catalog, project, e["id"], force=False)
            results.append({"id": e["id"], "result": "installed", **({"oldPath": st["path"]} if st.get("renamed") else {})})
        else:
            install_rule(catalog, project, e["id"])
            results.append({"id": e["id"], "result": "installed"})
        state["selected"].append(e["id"])
        state["declined"] = [d for d in state["declined"] if d != e["id"]]
    save_state(project, state)
    emit({"results": results, "next": [next_step(e) for e in entries if e["kind"] != "rule"]})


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
    old_paths: list[dict] = []
    for e in catalog["entries"]:
        st = entry_status(project, e)
        if e["id"] in state["selected"] and not st["installed"]:
            missing.append(e["id"])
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
    platform_gap = [p for p in detect_project(project)["platforms"] if p not in state["platforms"]] if state["platforms"] else []

    report = {
        "selfUpdate": SELF_NAME in updates,
        "updates": [u for u in updates if u != SELF_NAME],
        "rulesChanged": drift,
        "rulesUnchecked": unchecked,
        "renamed": renamed,
        "oldPaths": old_paths,
        "missing": missing,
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
        "missing": "install <ID...> で入れ直す",
        "newEntries": "入れるか断るかをユーザーに聞く。聞けないときは install も decline もせず、最後の返事で聞く",
        "addPlatforms": "why を理由に添えて足すことを勧め、ユーザーに聞く",
    }
    report["next"] = {k: v for k, v in hints.items() if report[k]}
    actions = sum(
        len(report[k]) for k in ("updates", "rulesChanged", "rulesUnchecked", "renamed", "oldPaths", "missing", "newEntries", "addPlatforms")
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
    i.add_argument("--module", help="library を足す Gradle module (例: :composeApp)。候補が 2 つ以上のときに要る")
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
