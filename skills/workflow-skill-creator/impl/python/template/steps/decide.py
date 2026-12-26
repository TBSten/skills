"""decide: agent に判断を聞く (TODO: 質問と schema を置き換える)。"""
import json
from pathlib import Path

from lib import wf

SCHEMA = Path(__file__).resolve().parent.parent / "schemas" / "decide-example.json"

DESC = "最初に整理するファイルを agent に選ばせる"


def run(params: dict[str, str]) -> None:
    answer = wf.ask("decide-example", SCHEMA, f"""{wf.work_dir() / 'targets.txt'} に並んだファイルを読み、どれを最初に整理すべきか 1 つ選ぶ。
選んだ理由を 1 文で書く。
""")
    (wf.work_dir() / "decision.json").write_text(json.dumps(answer, ensure_ascii=False))
