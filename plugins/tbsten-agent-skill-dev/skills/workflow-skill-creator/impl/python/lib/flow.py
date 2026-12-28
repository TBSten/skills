"""flow.py: エントリーポイントを「1 行 1 工程」で書くための層 (wf.py の上に載る)。

このファイルは手で編集しない。更新は workflow-skill-creator の scaffold.sh --update-lib で行う。

エントリーポイントから使う関数 (flow:begin〜flow:end の間に、1 行 1 工程で書く):
    setup(description="...")
        標準の引数を処理し、聞き方を決めて疎通確認する。固有の引数は steps/args.py の add_arguments(parser) で足す。
        解析した引数は flow.args() で読める
    step("ID")
        script で進める工程を実行する。本体は steps/<ID>.py (ID の - と . は _ に読み替える) の run(params)
    ask("ID")
        agent に聞く工程を実行する。本体の置き方は step と同じで、中で wf.ask を呼ぶ
        (step の工程が wf.ask を呼ぶと 2 で終わる。聞く工程は必ず ask と書く)
    finish(result=None)
        結果の JSON を stdout の最後の行に出して 0 で終わる。
        result を省くと、最後に動いた工程が返した dict、無ければ work_dir()/result.json、それも無ければ {"status": "done"} を出す
    分岐は「if 条件の関数(): step("ID")」と書く。条件の関数は、その値を作る工程のファイルに置く
工程のファイル (steps/<ID>.py) に書くもの:
    def run(params: dict[str, str])   工程の本体。失敗は例外で表す (失敗したら lib が agent に相談する)
    DESC = "何をする工程か"            失敗時の相談に使う (省ける)
    PARAMS = {"NAME": (値, r"正規表現")}  agent が変えてよい値 (省ける)。値を引数から決めるときは lambda args: args.base と書く
    SKIPPABLE = True                   飛ばしても後の工程が成り立つときだけ (省ける)
    ファイル名は工程 ID の - と . を _ に読み替えたもの (工程 collect-commits は steps/collect_commits.py)
    retry_with で直った param は、その工程の run(params) にしか渡らない。後の工程でも使う値は work_dir() に書き残す
    工程の中の print は file=sys.stderr に出す (stdout の最後の行を結果の JSON にするため)
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from typing import Any

from . import wf

_args: argparse.Namespace | None = None
_last: Any = None


def _module(name: str, required: bool = True, step_id: str = "") -> Any:
    try:
        return importlib.import_module(f"steps.{name}")
    except ModuleNotFoundError as e:
        if e.name != f"steps.{name}":
            raise
        if required:
            wf._err(f"工程 {step_id or name} のファイル steps/{name}.py が無い")
            sys.exit(2)
        return None


def setup(description: str = "", argv: list[str] | None = None) -> argparse.Namespace:
    global _args
    mod = _module("args", required=False)
    _args = wf.setup(description=description, add_arguments=getattr(mod, "add_arguments", None), argv=argv)
    (wf.work_dir() / "result.json").unlink(missing_ok=True)  # 前回の実行の結果を finish が拾わないようにする
    return _args


def args() -> argparse.Namespace:
    if _args is None:
        wf._err("flow.args() より先に setup を呼ぶ")
        sys.exit(2)
    return _args


def _run(kind: str, step_id: str) -> Any:
    global _last
    mod = _module(step_id.replace("-", "_").replace(".", "_"), step_id=step_id)
    if not callable(getattr(mod, "run", None)):
        wf._err(f"工程 {step_id}: {mod.__name__} に run(params) が無い")
        sys.exit(2)
    params = {name: (value(args()) if callable(value) else value, pattern)
              for name, (value, pattern) in (getattr(mod, "PARAMS", None) or {}).items()}
    result = wf.step(step_id, mod.run, desc=getattr(mod, "DESC", ""), params=params,
                     skippable=bool(getattr(mod, "SKIPPABLE", False)), kind=kind)
    if isinstance(result, dict):
        _last = result
    return result


def step(step_id: str) -> Any:
    return _run("script", step_id)


def ask(step_id: str) -> Any:
    return _run("ask", step_id)


def finish(result: dict | None = None) -> None:
    if result is None:
        result = _last
    if result is None:
        f = wf.work_dir() / "result.json"
        result = json.loads(f.read_text()) if f.exists() else {"status": "done"}
    wf.done(result)
