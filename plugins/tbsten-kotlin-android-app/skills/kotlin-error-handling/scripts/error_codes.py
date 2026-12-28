#!/usr/bin/env python3
"""Lists the error codes used in AppError.kt and the next free code of each category (kotlin-error-handling skill).

Categories: 1=ネットワーク・通信 2=認証・認可 3=データ 9=その他 (a new category digit may be used as well).

Usage:
  error_codes.py <AppError.kt>                    list every code and the next free one per category
  error_codes.py <AppError.kt> --category 3       print only the next free code of category 3 (last line: NEXT 3xxx)

Exit 0 ok / 1 when the file has no codes or a code is used twice (see FIX: on stderr).
Standard library only. Run it as-is; do not edit or reimplement it.
"""
import argparse
import re
import sys

NAMES = {"1": "ネットワーク・通信", "2": "認証・認可", "3": "データ", "9": "その他"}


def fail(what, fix):
    print("ERROR error_codes: " + what, file=sys.stderr)
    print("FIX: " + fix, file=sys.stderr)
    sys.exit(1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("app_error")
    p.add_argument("--category", choices=list("123456789"))
    a = p.parse_args()
    try:
        with open(a.app_error, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        fail("AppError.kt を読めない: %s" % e, "setup で置いた AppError.kt のパスを渡す")

    codes = []  # (code, class name or "")
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("*"):
            continue
        for m in re.finditer(r"\"(\d{4})\"", line):
            name = re.search(r"class\s+(\w+)", line)
            codes.append((m.group(1), name.group(1) if name else ""))
    if not codes:
        fail("エラーコード (\"1001\" のような 4 桁の文字列) が見つからない", "AppError.kt のパスが正しいか確かめる")
    seen = {}
    for code, name in codes:
        if code in seen:
            fail("コード %s が 2 回使われている (%s, %s)" % (code, seen[code] or "?", name or "?"),
                 "どちらかを空いているコードに変える")
        seen[code] = name

    def next_free(cat):
        used = {int(c) for c in seen if c[0] == cat}
        n = int(cat) * 1000 + 1
        while n in used:
            n += 1
        return "%04d" % n

    if a.category:
        print("NEXT %s" % next_free(a.category))
        return
    for code, name in sorted(codes):
        print("%s %s" % (code, name or "(base)"))
    for cat in sorted({c[0] for c in seen} | set(NAMES)):
        print("NEXT %s %s" % (next_free(cat), NAMES.get(cat, "")))


if __name__ == "__main__":
    main()
