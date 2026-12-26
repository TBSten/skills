"""wf.py: ワークフロー CLI の Python 実装 (workflow-skill-creator の references/spec/workflow-cli.md を満たす)。

生成した skill の scripts/lib/ にコピーして import する。標準ライブラリだけで動く (Python 3.9 以上)。
このファイルは手で編集しない。更新は workflow-skill-creator の scaffold.sh --update-lib で行う。

エントリーポイントは lib/flow.py の setup / step / ask / finish で書く (使い方は flow.py の冒頭)。
このファイルはその下の層で、工程 (steps/) からは ask / run / work_dir を使う。

下の層の関数 (flow.py が使う。直接呼んでもよい):
    args = setup(description="...", add_arguments=lambda p: p.add_argument("--dry-run", action="store_true"))
        標準の引数を処理し、聞き方を決めて疎通確認する。固有の引数は add_arguments で足す
    step("collect", fn, desc="...", params={"LIMIT": ("20", r"^[0-9]+$")}, skippable=False)
        工程を実行する。fn(params: dict[str, str]) を呼び、失敗 (例外) したら agent に相談する
    done({"status": "done", ...})
        結果の JSON を stdout の最後の行に出して 0 で終わる
工程 (steps/) から使う関数:
    ask("ID", "schemas/x.json", "質問本文", no_context=False) -> dict
        答えを返す。答えを得られなければ AskFailed を投げ、CLI は 4 で終わる
    run(["git", "log", ...]) -> str
        コマンドを実行して stdout を返す。失敗したら stderr 付きの例外を投げる (相談に stderr が渡る)
    work_dir() -> Path
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

MIN_CLAUDE_VERSION = "2.1.132"
PRESETS = "{CLAUDE_DEFAULT} {CLAUDE_FORK} {CLAUDE_NO_CONTEXT} {HUMAN} {PARENT} {FIXTURE:dir}"

EPILOG = """Exit codes:
  0 完了 / 1 エラー / 2 使い方の誤り / 4 agent から有効な答えを得られなかった / 5 ワークフローの直しが要る"""


class AskFailed(Exception):
    """agent から有効な答えを得られなかった。"""


class _State:
    mode = ""
    spec = ""
    command = ""
    command_no_context = ""
    fixture_dir = ""
    claude_preset = False
    run_id = ""
    state_dir = Path(".wf")
    step_seq = 0
    ask_failed = False
    kind = ""  # 実行中の工程の種別 ("script" の間は ask を呼べない)


S = _State()


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def _log(msg: str) -> None:
    print(f"[ask] {msg}", file=sys.stderr, flush=True)


def _err(msg: str) -> None:
    print(f"[ask] ERROR: {msg}", file=sys.stderr, flush=True)


def work_dir() -> Path:
    return S.state_dir / "work"


# ---- 聞き方 ----

def _preset_command(kind: str) -> str:
    tools = "--allowedTools Read,Grep,Glob"
    resume = ' --resume "$CLAUDE_CODE_SESSION_ID" --fork-session' if kind == "fork" else ""
    # 出力は claude の JSON のまま {OUTPUT_FILE} に書き、.result の取り出しはライブラリがする (jq を要らなくする)
    return f"claude -p{resume} --output-format json {tools} < {{PROMPT_FILE}} > {{OUTPUT_FILE}}"


def _version_tuple(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def _can_fork() -> bool:
    if not os.environ.get("CLAUDE_CODE_SESSION_ID"):
        return False
    try:
        out = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    v = out.split()[0] if out.split() else ""
    return bool(v) and _version_tuple(v) >= _version_tuple(MIN_CLAUDE_VERSION)


def _require(*cmds: str) -> None:
    for c in cmds:
        if shutil.which(c) is None:
            _err(f"{c} が見つからない。インストールするか、--ask-command で別の聞き方を指定する")
            sys.exit(2)


def presets_text() -> str:
    return "\n".join([
        "{CLAUDE_DEFAULT}     呼び出し元セッションを fork できれば {CLAUDE_FORK}、できなければ {CLAUDE_NO_CONTEXT}",
        f"{{CLAUDE_FORK}}        {_preset_command('fork')}",
        f"{{CLAUDE_NO_CONTEXT}}  {_preset_command('no-context')}",
        "{HUMAN}              端末で人に聞く (- でも同じ)",
        "{PARENT}             ASK 行を出し、呼び出し元の agent が out.json を書くのを待つ",
        "{FIXTURE:dir}        dir/ID.json を答えとして返す (テスト用)",
    ])


def _init_ask(spec: str) -> None:
    source = "flag"
    if not spec:
        if os.environ.get("WF_ASK_COMMAND"):
            spec, source = os.environ["WF_ASK_COMMAND"], "env"
        else:
            source = "auto"
            if os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CLAUDECODE") == "1":
                spec = "{CLAUDE_DEFAULT}"
            elif sys.stdin.isatty() and sys.stderr.isatty():
                spec = "{HUMAN}"
            else:
                _err("agent への聞き方を決められない。--ask-command か WF_ASK_COMMAND を指定する (例: --ask-command='{CLAUDE_DEFAULT}')")
                sys.exit(2)
    S.spec = spec
    if spec in ("{HUMAN}", "-"):
        S.mode = "human"
    elif spec == "{PARENT}":
        S.mode = "parent"
    elif spec.startswith("{FIXTURE:") and spec.endswith("}"):
        S.mode = "fixture"
        S.fixture_dir = spec[len("{FIXTURE:"):-1]
        if not Path(S.fixture_dir).is_dir():
            _err(f"fixture のディレクトリが無い: {S.fixture_dir}")
            sys.exit(2)
    elif spec in ("{CLAUDE_DEFAULT}", "{CLAUDE_FORK}", "{CLAUDE_NO_CONTEXT}"):
        S.mode = "command"
        S.claude_preset = True
        _require("claude")
        S.command_no_context = _preset_command("no-context")
        if spec == "{CLAUDE_NO_CONTEXT}":
            S.command = S.command_no_context
        elif _can_fork():
            S.command = _preset_command("fork")
        elif spec == "{CLAUDE_FORK}":
            _err(f"fork できない。CLAUDE_CODE_SESSION_ID が無いか、claude が {MIN_CLAUDE_VERSION} より古い")
            sys.exit(2)
        else:
            _log("呼び出し元のセッションを fork できないので、文脈なしで聞く (CLAUDE_CODE_SESSION_ID が無いか claude が古い)")
            S.command = S.command_no_context
    elif spec.startswith("{") and spec.endswith("}"):
        _err(f"知らないプリセット: {spec} (使えるもの: {PRESETS})")
        sys.exit(2)
    else:
        S.mode = "command"
        S.command = S.command_no_context = spec
    if S.mode == "command" and "{OUTPUT_FILE}" not in S.command:
        _err("ask-command に {OUTPUT_FILE} が無い。答えの JSON を {OUTPUT_FILE} に書くコマンドにする")
        sys.exit(2)
    (S.state_dir / "asks" / S.run_id).mkdir(parents=True, exist_ok=True)
    _log(f"mode={S.mode} source={source} spec={spec} run={S.run_id}")
    if S.mode == "command":
        _log(f"command: {S.command}")


# ---- 答えの検証 ----

def _type_ok(t: str, v: Any) -> bool:
    if t == "object":
        return isinstance(v, dict)
    if t == "array":
        return isinstance(v, list)
    if t == "string":
        return isinstance(v, str)
    if t == "boolean":
        return isinstance(v, bool)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool) or (isinstance(v, float) and v.is_integer())
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return True


def validate(value: Any, schema: dict, path: str = "答え") -> list[str]:
    """schema の一部 (type required enum pattern properties additionalProperties:false) で検査し、問題を返す。"""
    problems: list[str] = []
    t = schema.get("type")
    if t and not _type_ok(t, value):
        problems.append(f"{path} は {t} にする")
    if "enum" in schema and value not in schema["enum"]:
        problems.append(f"{path} は {', '.join(json.dumps(e, ensure_ascii=False) for e in schema['enum'])} のどれかにする")
    if "pattern" in schema and isinstance(value, str) and not re.search(schema["pattern"], value):
        problems.append(f"{path} は正規表現 {schema['pattern']} に合う文字列にする")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                problems.append(f"必須キー {path}.{k} が無い")
        props = schema.get("properties", {})
        for k, sub in props.items():
            if k in value:
                problems.extend(validate(value[k], sub, f"{path}.{k}"))
        if schema.get("additionalProperties", True) is False:
            for k in value:
                if k not in props:
                    problems.append(f"{path} に知らないキー {k} がある")
    return problems


def _parse_answer(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        stripped = "\n".join(l for l in text.splitlines() if not l.strip().startswith("```"))
        return json.loads(stripped)


# ---- 質問 ----

def _build_prompt(d: Path, feedback: str) -> str:
    parts = [
        "あなたは workflow script から呼び出された回答役の agent である。\n"
        "- ワークフローや script を自分で実行しない。下の質問に答えることだけが仕事である\n"
        "- 必要ならファイルを読んでよいが、ファイルを変更しない\n"
        "- 答えは下の JSON Schema に合う JSON だけを出力する。説明文やコードフェンスは付けない\n"
    ]
    ctx = os.environ.get("WF_CONTEXT_FILE")
    if ctx and Path(ctx).is_file():
        parts.append("\n## 背景\n\n" + Path(ctx).read_text())
    parts.append("\n## 質問\n\n" + (d / "question.md").read_text())
    parts.append("\n## 答えの JSON Schema\n\n" + (d / "schema.json").read_text())
    if feedback:
        parts.append(f"\n## 前回の答えの問題\n\n{feedback}\n")
    return "".join(parts)


def _subst(tmpl: str, d: Path, ask_id: str) -> str:
    for key, path in (("PROMPT_FILE", d / "prompt.md"), ("SCHEMA_FILE", d / "schema.json"),
                      ("OUTPUT_FILE", d / "out.json"), ("ASK_DIR", d)):
        tmpl = tmpl.replace("{" + key + "}", shlex.quote(str(path)))
    return tmpl.replace("{ASK_ID}", ask_id)


def _extract_claude_result(out: Path) -> bool:
    """claude -p --output-format json の出力から .result を取り出して out に書き直す。is_error なら失敗。"""
    try:
        data = json.loads(out.read_text())
    except (OSError, json.JSONDecodeError):
        return False
    if data.get("is_error"):
        _log(f"claude returned an error: {data.get('result', '')}")
        return False
    out.write_text(str(data.get("result", "")))
    return True


def _dispatch(d: Path, ask_id: str, no_context: bool) -> bool:
    timeout = _env_int("WF_ASK_TIMEOUT", 600)
    out = d / "out.json"
    if S.mode == "command":
        cmd = _subst(S.command_no_context if no_context else S.command, d, ask_id)
        with open(d / "command.log", "w") as log:
            try:
                r = subprocess.run(["bash", "-o", "pipefail", "-c", cmd], stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
            except subprocess.TimeoutExpired:
                return False
        if r.returncode != 0:
            return False
        return _extract_claude_result(out) if S.claude_preset else True
    if S.mode == "fixture":
        if ask_id == "_preflight":
            out.write_text('{"ok": true}\n')
            return True
        src = Path(S.fixture_dir) / f"{ask_id}.json"
        if not src.is_file():
            _err(f"fixture が無い: {src}")
            return False
        shutil.copyfile(src, out)
        return True
    if S.mode == "human":
        try:
            with open("/dev/tty", "r+") as tty:
                tty.write(f"\n===== 質問 ({ask_id}) =====\n{(d / 'prompt.md').read_text()}\n答えの JSON を 1 行で入力する: ")
                tty.flush()
                out.write_text(tty.readline())
        except OSError:
            _err("端末が無いので人に聞けない")
            return False
        return True
    if S.mode == "parent":
        pending = d / "pending"
        pending.write_text(f"{os.getpid()}\n")
        print(f"ASK {ask_id}: {d / 'prompt.md'} を読み、答えの JSON を {out} に書く", file=sys.stderr, flush=True)
        interval = _env_int("WF_ASK_POLL_INTERVAL", 2)
        waited = 0
        try:
            while waited < timeout:
                if out.is_file() and out.stat().st_size > 0:
                    try:
                        json.loads(out.read_text())
                        return True
                    except json.JSONDecodeError:
                        pass
                time.sleep(interval)
                waited += interval
            return False
        finally:
            pending.unlink(missing_ok=True)
    return False


def ask(ask_id: str, schema_file: str | Path, question: str, no_context: bool = False) -> dict:
    """agent に聞き、検証を通った答えを返す。答えを得られなければ AskFailed を投げる。"""
    if not S.mode:
        _err("ask より先に setup を呼ぶ")
        sys.exit(2)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", ask_id):
        _err(f"ask: ID は英数字と _ . - だけにする: '{ask_id}'")
        sys.exit(2)
    if S.kind == "script":
        _err(f"step の工程が ask ({ask_id}) を呼んだ。エントリーポイントで、その工程を ask(...) と書く")
        sys.exit(2)
    try:
        schema = json.loads(Path(schema_file).read_text())
    except (OSError, json.JSONDecodeError):
        _err(f"ask: schema ファイルが無いか JSON として読めない: {schema_file}")
        sys.exit(2)
    run_dir = S.state_dir / "asks" / S.run_id
    seq = len([p for p in run_dir.iterdir() if p.is_dir()]) + 1
    d = (run_dir / f"{seq:03d}-{ask_id}").resolve()
    d.mkdir(parents=True, exist_ok=True)
    (d / "schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n")
    (d / "question.md").write_text(question if question.endswith("\n") else question + "\n")
    retries = _env_int("WF_ASK_RETRIES", 2)
    feedback = ""
    for attempt in range(1, retries + 2):
        (d / "prompt.md").write_text(_build_prompt(d, feedback))
        for name in ("out.json", "answer.json"):
            (d / name).unlink(missing_ok=True)
        if _dispatch(d, ask_id, no_context):
            out = d / "out.json"
            text = out.read_text() if out.is_file() else ""
            if not text.strip():
                feedback = "答えが空だった。JSON だけを出力する"
            else:
                try:
                    answer = _parse_answer(text)
                except json.JSONDecodeError:
                    feedback = "答えが JSON として読めなかった。説明文を付けず JSON だけを出力する"
                else:
                    (d / "answer.json").write_text(json.dumps(answer, ensure_ascii=False, indent=2) + "\n")
                    sch = dict(schema)
                    sch.setdefault("type", "object")
                    problems = validate(answer, sch)
                    if not problems:
                        _log(f"answered: {ask_id} ({d})")
                        return answer
                    feedback = "\n".join(problems)
        else:
            feedback = "前回は答えを受け取れなかった (コマンドの失敗かタイムアウト)"
        _log(f"attempt {attempt} failed: {ask_id}: {feedback.replace(chr(10), ' ')}")
    _err(f"agent から有効な答えを得られなかった: {ask_id} (記録: {d})")
    S.ask_failed = True
    raise AskFailed(ask_id)


def _preflight() -> None:
    if S.mode in ("human", "parent"):
        _log(f"preflight: mode={S.mode} なので省略")
        return
    schema = S.state_dir / "asks" / S.run_id / "_preflight-schema.json"
    schema.write_text('{"type":"object","required":["ok"],"properties":{"ok":{"enum":[true]}}}\n')
    saved = os.environ.get("WF_ASK_RETRIES")
    os.environ["WF_ASK_RETRIES"] = "0"
    try:
        ask("_preflight", schema, '疎通確認である。{"ok": true} とだけ答える。', no_context=True)
    except AskFailed:
        _err(f"preflight: ask-command が動かない。{S.state_dir}/asks/{S.run_id}/*-_preflight/command.log を見る")
        sys.exit(4)
    finally:
        schema.unlink(missing_ok=True)
        if saved is None:
            os.environ.pop("WF_ASK_RETRIES", None)
        else:
            os.environ["WF_ASK_RETRIES"] = saved
    _log("preflight: OK")


# ---- エントリーポイント向け ----

def setup(description: str = "", add_arguments: Callable[[argparse.ArgumentParser], None] | None = None,
          argv: list[str] | None = None) -> argparse.Namespace:
    """標準の引数を処理し、聞き方を決めて疎通確認する。固有の引数は add_arguments で足す。"""
    p = argparse.ArgumentParser(description=description, epilog=EPILOG,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ask-command", default="", help=f"agent への聞き方。プリセット: {PRESETS}")
    p.add_argument("--context-file", help="毎回の質問に付ける背景")
    p.add_argument("--state-dir", help="状態とログの置き場 (既定: .wf)")
    p.add_argument("--list-presets", action="store_true", help="プリセットの展開後のコマンドを表示して終了")
    if add_arguments:
        add_arguments(p)
    args = p.parse_args(argv)
    if args.list_presets:
        print(presets_text())
        sys.exit(0)
    if args.context_file:
        os.environ["WF_CONTEXT_FILE"] = args.context_file
    if args.state_dir:
        os.environ["WF_STATE_DIR"] = args.state_dir
    S.state_dir = Path(os.environ.get("WF_STATE_DIR", ".wf"))
    S.run_id = os.environ.get("WF_RUN_ID") or f"{datetime.now():%Y%m%d-%H%M%S}-{os.getpid()}"
    _init_ask(args.ask_command)
    _preflight()
    work_dir().mkdir(parents=True, exist_ok=True)
    (S.state_dir / "steps" / S.run_id).mkdir(parents=True, exist_ok=True)
    return args


def run(cmd: list[str], **kw: Any) -> str:
    """コマンドを実行して stdout を返す。失敗したら stderr 付きの例外を投げる。"""
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"command failed (exit {r.returncode}): {shlex.join(cmd)}\n{r.stderr}")
    return r.stdout


def _recover_schema(actions: list[str], params: dict[str, tuple[str, str]]) -> dict:
    props: dict[str, Any] = {"action": {"enum": actions}, "reason": {"type": "string"}, "fix_hint": {"type": "string"}}
    if params:
        props["params"] = {"type": "object", "additionalProperties": False,
                           "properties": {k: {"type": "string", "pattern": pat} for k, (_, pat) in params.items()}}
    return {"type": "object", "required": ["action", "reason"], "properties": props}


def step(step_id: str, fn: Callable[[dict[str, str]], Any], desc: str = "",
         params: dict[str, tuple[str, str]] | None = None, skippable: bool = False, kind: str = "") -> Any:
    """工程を実行する。失敗したら agent に相談し、その答えに従う。fn の戻り値を返す (skip なら None)。"""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", step_id):
        _err(f"step: 工程 ID は英数字と _ . - だけにする: '{step_id}'")
        sys.exit(2)
    params = dict(params or {})
    values = {}
    for name, (value, pattern) in params.items():
        if not re.search(pattern, value):
            _err(f"step {step_id}: param {name} の値 '{value}' が {pattern} に合わない")
            sys.exit(2)
        values[name] = value
    S.step_seq += 1
    sdir = S.state_dir / "steps" / S.run_id / f"{S.step_seq:03d}-{step_id}"
    sdir.mkdir(parents=True, exist_ok=True)
    max_consults = _env_int("WF_RECOVER_MAX", 2)
    consults = 0
    attempt = 0
    while True:
        attempt += 1
        log = sdir / f"attempt-{attempt}.log"
        _log(f"step {step_id} (attempt {attempt})")
        try:
            if os.environ.get("WF_FAIL_STEP") == step_id and attempt == 1:
                raise RuntimeError(f"injected failure (WF_FAIL_STEP={step_id})")
            S.kind = kind
            try:
                result = fn(dict(values))
            finally:
                S.kind = ""
        except AskFailed:
            (sdir / "status").write_text("failed\n")
            _err(f"工程 {step_id} で agent から有効な答えを得られなかった")
            sys.exit(4)
        except Exception as e:  # noqa: BLE001 - 工程の失敗はすべて相談に回す
            error_text = "".join(traceback.format_exception(type(e), e, e.__traceback__))
            log.write_text(error_text)
            print(error_text, file=sys.stderr, end="", flush=True)
        else:
            (sdir / "status").write_text("done\n")
            return result
        if consults >= max_consults:
            (sdir / "status").write_text("failed\n")
            _err(f"工程 {step_id} が失敗し、相談の上限 ({max_consults} 回) に達した (記録: {sdir})")
            sys.exit(1)
        consults += 1
        actions = ["retry"] + (["retry_with"] if params else []) + ["abort", "fix_workflow"] + (["skip"] if skippable else [])
        schema_file = sdir / "recover-schema.json"
        schema_file.write_text(json.dumps(_recover_schema(actions, params), ensure_ascii=False, indent=2) + "\n")
        plist = "\n".join(f"- {k} = '{values[k]}' (許す形: {pat})" for k, (_, pat) in params.items()) or "  (なし)"
        tail = "\n".join(log.read_text().splitlines()[-50:])
        question = f"""ワークフローの工程が失敗した。どうするかを決める。

- 工程: {step_id}
- 何をする工程か: {desc or '(説明なし)'}
- 何回目の実行か: {attempt} (相談はあと {max_consults - consults} 回)
- 失敗した処理: {getattr(fn, '__module__', '')}.{getattr(fn, '__name__', fn)}
- 作業ディレクトリ: {work_dir()}
- 変えてよい値 (params):
{plist}

### エラー (末尾)

```
{tail}
```

### 選べる action

- retry: 同じ値でやり直す (一時的な失敗のとき)
- retry_with: params を変えてやり直す (値が原因のとき。params に変える値を書く)
- skip: この工程を飛ばす (飛ばしてよい工程のときだけ選べる)
- abort: ワークフローを止める (続けても意味がないとき)
- fix_workflow: ワークフローの script を直す必要がある (前提の想定違い・バグ)。fix_hint に直し方を書く
"""
        try:
            answer = ask(f"recover-{step_id}", schema_file, question)
        except AskFailed:
            (sdir / "status").write_text("failed\n")
            _err(f"工程 {step_id} の相談で agent から有効な答えを得られなかった")
            sys.exit(4)
        action = answer["action"]
        _log(f"recover {step_id}: {action} ({answer.get('reason', '')})")
        if action == "retry_with":
            values.update({k: v for k, v in (answer.get("params") or {}).items() if k in values})
        elif action == "skip":
            (sdir / "status").write_text("skipped\n")
            print(f"[step] skipped {step_id}", file=sys.stderr, flush=True)
            return None
        elif action == "abort":
            (sdir / "status").write_text("failed\n")
            _err(f"工程 {step_id}: agent が中断を選んだ")
            sys.exit(1)
        elif action == "fix_workflow":
            (sdir / "status").write_text("failed\n")
            diag = S.state_dir / "diagnosis.json"
            diag.write_text(json.dumps({"step": step_id, "error": tail, "reason": answer.get("reason", ""),
                                        "fix_hint": answer.get("fix_hint", "")}, ensure_ascii=False, indent=2) + "\n")
            print(f"NEEDS_FIX {diag.resolve()}", file=sys.stderr, flush=True)
            sys.exit(5)


def done(result: dict) -> None:
    """結果の JSON を stdout の最後の行に出して 0 で終わる。"""
    print(json.dumps(result, ensure_ascii=False), flush=True)
    sys.exit(0)
