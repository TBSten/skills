#!/usr/bin/env python3
"""skill / rule / prompt の名前と skill の中のファイル名が、言葉の辞書 (vocabulary.json) に沿っているかを検査する。

決まりは .claude/rules/naming.md。usage は check.sh を参照。

検査するもの:
  - skills/<name>, rules/<name>, prompts/<name> の <name>
  - skills/<name>/ の中のディレクトリ名・ファイル名 (example/ evals/ assets/ の中は除く。利用者のプロジェクトの写しなので)
言葉は名前を英数字以外 (- _ . など) で区切った単語で見る。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOCABULARY = Path(__file__).resolve().parent / "vocabulary.json"
KINDS = ("skills", "rules", "prompts")
# 利用者のプロジェクトに置く物・その写しなので、こちらの命名の決まりを当てない
SKIP_INNER_DIRS = {"example", "evals", "assets", "node_modules"}


def load_vocabulary(path: Path = VOCABULARY) -> list[dict]:
    words = json.loads(path.read_text(encoding="utf-8"))["words"]
    seen: dict[str, str] = {}
    for w in words:
        for term in [w["canonical"], *w.get("synonyms", [])]:
            if term in seen:
                raise SystemExit(
                    f"ERROR: vocabulary.json で '{term}' が 2 か所にある ('{seen[term]}' と '{w['canonical']}')\n"
                    "  fix: どちらか 1 つの見出し語にまとめる"
                )
            seen[term] = w["canonical"]
        if w.get("skill_name", "any") not in ("any", "avoid", "prefix"):
            raise SystemExit(f"ERROR: vocabulary.json の '{w['canonical']}' の skill_name は any / avoid / prefix のどれか")
    return words


def tokens(name: str) -> list[str]:
    return [t for t in re.split(r"[^a-z0-9]+", name.lower()) if t]


def check_name(name: str, *, is_skill_name: bool, words: list[dict]) -> list[str]:
    """1 つの名前の違反を返す。"""
    found = []
    toks = tokens(name)
    for w in words:
        for syn in w.get("synonyms", []):
            if syn in toks:
                found.append(f"'{syn}' ではなく '{w['canonical']}' を使う ({w['meaning']})")
        if not is_skill_name:
            continue
        policy = w.get("skill_name", "any")
        if policy == "avoid" and w["canonical"] in toks:
            found.append(f"skill 名に '{w['canonical']}' を入れない。{w['hint']}")
        if policy == "prefix" and w["canonical"] in toks[1:]:
            found.append(f"'{w['canonical']}' は skill 名の先頭にだけ置く。{w['hint']}")
    return found


def violations(paths: list[str], words: list[dict]) -> dict[str, list[str]]:
    """リポジトリ内のファイル一覧から、名前ごとの違反を返す。key は名前の付いたパス。"""
    names: dict[str, tuple[str, bool]] = {}
    for p in paths:
        parts = p.split("/")
        if len(parts) < 3 or parts[0] not in KINDS:
            continue
        kind, top = parts[0], parts[1]
        names[f"{kind}/{top}"] = (top, kind == "skills")
        if kind != "skills":
            continue
        for i in range(2, len(parts)):
            if parts[i] in SKIP_INNER_DIRS and i < len(parts) - 1:
                break
            names["/".join(parts[: i + 1])] = (parts[i], False)
    result = {}
    for path, (name, is_skill_name) in sorted(names.items()):
        found = check_name(name, is_skill_name=is_skill_name, words=words)
        if found:
            result[path] = found
    return result


def git_files(ref: str | None) -> list[str]:
    cmd = ["git", "-C", str(ROOT)] + (["ls-tree", "-r", "--name-only", ref] if ref else ["ls-files", "--cached", "--others", "--exclude-standard"])
    try:
        return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.splitlines()
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"ERROR: git のファイル一覧が取れない: {' '.join(cmd)}\n  why: {e.stderr.strip()}\n  fix: --base に存在する ref を渡す (CI では fetch-depth: 0 にする)")


def print_table(words: list[dict]) -> None:
    print("| 使う言葉 | 意味 | 使わない言葉 | skill 名での扱い |")
    print("|---|---|---|---|")
    label = {"any": "どこでもよい", "avoid": "入れない", "prefix": "先頭だけ"}
    for w in words:
        print(f"| `{w['canonical']}` | {w['meaning']} | {', '.join(f'`{s}`' for s in w.get('synonyms', []))} | {label[w.get('skill_name', 'any')]} |")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", help="この ref に無かった違反だけを見る (PR 用)")
    ap.add_argument("--list", action="store_true", help="辞書を Markdown の表で出す")
    ap.add_argument("--name", help="1 つの skill 名候補だけを検査する")
    args = ap.parse_args(argv)
    words = load_vocabulary()

    if args.list:
        print_table(words)
        return 0
    if args.name:
        found = check_name(args.name, is_skill_name=True, words=words)
        for f in found:
            print(f"NG {args.name}: {f}")
        if not found:
            print(f"OK {args.name}")
        return 1 if found else 0

    now = violations(git_files(None), words)
    if args.base:
        before = violations(git_files(args.base), words)
        now = {p: [f for f in fs if f not in before.get(p, [])] for p, fs in now.items()}
        now = {p: fs for p, fs in now.items() if fs}
    for path, fs in now.items():
        for f in fs:
            print(f"NG {path}: {f}")
    if now:
        print(
            f"\n{len(now)} 件の名前が .claude/rules/naming.md の言葉の決まりに沿っていない。\n"
            "  fix: 名前を直す。辞書の方が合わないなら scripts/naming-check/vocabulary.json を直す",
            file=sys.stderr,
        )
        return 1
    print("OK naming-check")
    return 0


if __name__ == "__main__":
    sys.exit(main())
