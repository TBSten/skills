"""collect: 対象の Markdown を列挙する (TODO: 実際の処理に置き換える)。"""
import sys
from pathlib import Path

from lib import wf

DESC = "対象の Markdown を列挙する"
PARAMS = {"LIMIT": ("20", r"^[0-9]+$")}


def run(params: dict[str, str]) -> None:
    targets = sorted(str(p) for p in Path(".").glob("*.md"))[: int(params["LIMIT"])]
    (wf.work_dir() / "targets.txt").write_text("".join(f"{t}\n" for t in targets))
    print(f"[collect] {len(targets)} files", file=sys.stderr)


def no_targets() -> bool:
    """フローの分岐に使う条件。値を作る工程のファイルに置く。"""
    return not (wf.work_dir() / "targets.txt").read_text().strip()
