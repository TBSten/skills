"""apply: 決まった内容を反映する (TODO: 実際の処理に置き換える)。"""
import json
import sys

from lib import wf

DESC = "選んだファイルを報告する"


def run(params: dict[str, str]) -> dict:
    decision = json.loads((wf.work_dir() / "decision.json").read_text())
    print(f"[apply] chosen: {decision['file']}", file=sys.stderr)
    return {"status": "done", "file": decision["file"], "priority": decision["priority"]}
