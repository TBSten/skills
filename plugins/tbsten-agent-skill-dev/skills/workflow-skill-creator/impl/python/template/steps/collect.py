"""collect: 対象の Markdown を列挙する (TODO: 実際の処理に置き換える)。"""
import sys
from pathlib import Path

from lib import wf


def run(params: dict[str, str]) -> None:
    targets = sorted(str(p) for p in Path(".").glob("*.md"))[: int(params["LIMIT"])]
    (wf.work_dir() / "targets.txt").write_text("".join(f"{t}\n" for t in targets))
    print(f"[collect] {len(targets)} files", file=sys.stderr)
