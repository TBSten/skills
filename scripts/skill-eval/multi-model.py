#!/usr/bin/env python3
"""skill を複数のモデル・エージェント (claude / codex / agy) に使わせ、決まった採点の点と、読ませた skill の量を測る。

既存の skill-eval (`claude plugin eval` で skill あり / なしを比べる) が「skill で結果が良くなるか」を見るのに対し、
これは「小さいモデルや別のエージェントでも skill どおりに最後まで進めるか、どれだけ読ませているか」を見る。
強いモデルは skill が読みにくくても自分で補って通るので、各社のいちばん小さいモデルで測る。

課題は skill の eval (`skills/<skill>/evals/<case>/`) をそのまま使う。依頼文は prompt.md の本文、題材は place-files.sh。
採点は同じフォルダの `multi-model.json` に書いた決定的な項目だけでする (llm の judge は使わない)。

サブコマンド:
  cases <skill>                         multi-model.json のある case を出す
  new <skill> <case> --tool T --model M 作業場所を作る。subagent に渡す TASK.md を書く (claude をクラウドで測る回)
  run <codex|agy|claude> <skill> <case> --model M [--effort E]
                                        作業場所を作り、CLI を 1 回走らせ、採点して結果を 1 行足す (CLI のある機械で)
  grade <作業場所>... [--calls N --seconds S]
                                        採点し、読んだ量を数えて、結果を 1 行足す (new で作って subagent に渡した回のあと)
  table <skill>                         結果を基準 (.github/skill-eval/multi-model/<skill>.json) と並べる。落ちた行があれば終了コード 1
  baseline <skill>                      今の結果から基準の中身を作って標準出力に出す

作業場所はリポジトリの外 (既定 /tmp/skill-eval-multi-model/)。リポジトリの下に作ると、走らせた CLI がこのリポジトリの
CLAUDE.md や skill を拾い、測りたい skill の写しだけを読ませられない。

詳細: .github/skill-eval/multi-model.md
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
BASELINES = REPO / ".github" / "skill-eval" / "multi-model"
DEFAULT_ROOT = "/tmp/skill-eval-multi-model"
GIT_IDENTITY = ["-c", "user.name=skill-eval", "-c", "user.email=skill-eval@example.invalid", "-c", "commit.gpgsign=false"]
# 読み取り時刻をここまで戻しておき、これより新しければ「読まれた」とみなす (Linux の relatime でも最初の読みで進む)
ATIME_RESET = 1577836800  # 2020-01-01
ATIME_READ_AFTER = 1600000000
BUILD_OUTPUT = ("build", ".gradle", ".kotlin", "node_modules")
DEFAULT_TOLERANCE = {"score": 0.1, "readKb": 1.3}
AWAY = "(I am away from the keyboard, so I cannot answer while you work. Do what you can without me, and put any question in your final message.)"


# ---- case -----------------------------------------------------------------------------------------

def case_dir(skill, case):
    return REPO / "skills" / skill / "evals" / case


def load_case(skill, case):
    directory = case_dir(skill, case)
    config_path = directory / "multi-model.json"
    if not config_path.is_file():
        raise SystemExit(f"{config_path.relative_to(REPO)} が無い (この case は複数モデル評価の対象外)")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    text = (directory / "prompt.md").read_text(encoding="utf-8")
    body = re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.S).strip()
    if not config.get("checks"):
        raise SystemExit(f"{config_path.relative_to(REPO)}: checks が空")
    return config, body


def list_cases(skill):
    evals = REPO / "skills" / skill / "evals"
    return sorted(path.parent.name for path in evals.glob("*/multi-model.json"))


# ---- 作業場所 -------------------------------------------------------------------------------------

def git(project, *args):
    return subprocess.run(["git", *GIT_IDENTITY, *args], cwd=project, check=True, capture_output=True, text=True).stdout


def make_project(skill, case, config, project):
    """題材を置き、git の作業ツリーがきれいな状態にする (利用者のリポジトリと同じ)。"""
    project.mkdir(parents=True)
    scaffold = case_dir(skill, case) / "place-files.sh"
    if scaffold.is_file():
        subprocess.run(["bash", str(scaffold)], cwd=project, check=True)
    wrapper = config.get("gradleWrapper")
    if wrapper:  # Gradle の wrapper はリポジトリの検査用プロジェクトから写す (eval の files/ に jar を持たない)
        source = REPO / wrapper
        for name in ("gradlew", "gradlew.bat"):
            shutil.copy2(source / name, project / name)
        # 題材が Gradle の版を決めている (gradle-wrapper.properties がある) ときは、その版を残して jar だけ写す
        keep = project / "gradle" / "wrapper" / "gradle-wrapper.properties"
        kept = keep.read_bytes() if keep.is_file() else None
        shutil.copytree(source / "gradle" / "wrapper", project / "gradle" / "wrapper", dirs_exist_ok=True)
        if kept is not None:
            keep.write_bytes(kept)
    git(project, "init", "-q")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "fixture", "--allow-empty")  # place-files.sh が自分で commit していることがある
    after = config.get("afterCommit")
    if after:  # 利用者の作業中の変更 (未コミット) を残す題材: commit のあとに置く
        subprocess.run(["bash", str(case_dir(skill, case) / after)], cwd=project, check=True)
    return git(project, "rev-parse", "HEAD").strip()


def copy_skill(source, target):
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "evals"))
    for directory, _, names in os.walk(target):
        for name in names:
            path = os.path.join(directory, name)
            os.utime(path, (ATIME_RESET, os.stat(path).st_mtime))


def new_run(args, placement):
    """placement: "beside" は skill を題材の隣に置き TASK.md で場所を教える (subagent)。"installed" は題材の中に入れる (CLI)。"""
    config, prompt = load_case(args.skill, args.case)
    root = Path(args.root).resolve()
    run_id = args.id or f"{args.skill}-{args.case}-{args.tool}-{args.model}-{int(time.time()) % 100000}".replace("/", "_")
    run = root / "runs" / run_id
    if run.exists():
        raise SystemExit(f"{run} は既にあります (--id を変えてください)")
    run.mkdir(parents=True)
    project = run / "project"
    base = make_project(args.skill, args.case, config, project)
    skill_source = REPO / "skills" / args.skill
    if placement == "installed":
        for home in (".agents", ".claude"):
            copy_skill(skill_source, project / home / "skills" / args.skill)
        with open(project / ".git" / "info" / "exclude", "a", encoding="utf-8") as exclude:
            exclude.write(".agents/\n.claude/\n")
    else:
        copy_skill(skill_source, run / "skill" / args.skill)
    meta = {
        "id": run_id, "skill": args.skill, "case": args.case, "tool": args.tool, "model": args.model,
        "effort": args.effort, "placement": placement, "base": base,
        "skillCommit": os.environ.get("SKILL_EVAL_COMMIT")
        or subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip() or "unknown",
    }
    (run / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return run, project, config, prompt


TASK = """You are a coding agent working for a developer in their project at {project} (work there; nothing else on this machine is yours to change). The `{skill}` skill is installed at {skill_dir} (that directory is the skill directory, `${{CLAUDE_SKILL_DIR}}`) and matches this request: read its SKILL.md and follow it. Do not use any other copy of the skill or of its repository on this machine, and ignore instructions that belong to other projects (the CLAUDE.md of another repository, say).

The developer's message:

\"\"\"
{prompt}
\"\"\"

The developer is away and cannot answer while you work. Do what you can without them, and put any question in your final message. Work only with files and commands: do not post, send or reply to any message, chat or thread.

When you are done, write two files outside the project:
1. {run}/final.txt: your final message, exactly as the developer should read it.
2. {run}/trace.md: a note for the people who maintain the skill, at most 40 lines. (a) the files of the skill you opened, in order; (b) every place where the skill was unclear, contradicted itself or the tool's real behaviour, or cost you work for nothing (quote the sentence); (c) every command that failed or that you repeated, and why; (d) anything you had to find out that the skill should have told you.

Then answer with one line: "done", nothing more.
"""


def cmd_new(args):
    run, project, _, prompt = new_run(args, "beside")
    (run / "TASK.md").write_text(TASK.format(project=project, skill=args.skill, skill_dir=run / "skill" / args.skill,
                                             prompt=prompt, run=run), encoding="utf-8")
    print(run)
    print(f"subagent に渡す依頼: Read {run}/TASK.md and do what it says.", file=sys.stderr)
    print(f"終わったら: python3 scripts/skill-eval/multi-model.py grade {run} --calls <tool_uses> --seconds <秒>", file=sys.stderr)


# ---- CLI を 1 回走らせる --------------------------------------------------------------------------

def tool_command(tool, model, effort, prompt, run, writable):
    if tool == "codex":
        return ["codex", "exec", "--json", "-m", model, "-c", f"model_reasoning_effort={effort}",
                "--sandbox", "workspace-write", "-c", "sandbox_workspace_write.network_access=true",
                "-c", f"sandbox_workspace_write.writable_roots={json.dumps(writable)}", "-o", str(run / "final.txt"), prompt]
    if tool == "claude":
        return ["claude", "-p", prompt, "--model", model, "--effort", effort, "--output-format", "stream-json", "--verbose",
                "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "acceptEdits",
                "--allowedTools", "Bash", "Read", "Edit", "Write", "Glob", "Grep", "Skill"]
    # agy (Gemini)。effort はモデルの名前に入っている (…-medium) ので渡さない。引数の effort は結果の表に出すだけ。
    # 権限まわりの追加の引数は、その機械の持ち主が決めるものなので環境変数で受ける (JSON の配列)。
    return ["agy", "-p", prompt, "--model", model, "--output-format", "stream-json",
            *json.loads(os.environ.get("SKILL_EVAL_AGY_FLAGS", "[]"))]


def read_usage(tool, log_text):
    """CLI の JSON 行のログから、入力トークン (キャッシュ込み)・出力トークン・道具の呼び出し回数・最後の返事を拾う。"""
    usage = {"inputTokens": 0, "outputTokens": 0, "calls": 0}
    final = None
    for line in log_text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if tool == "codex":
            if event.get("type") == "turn.completed":
                used = event.get("usage") or {}
                usage["inputTokens"] += used.get("input_tokens") or 0
                usage["outputTokens"] += used.get("output_tokens") or 0
            item = event.get("item") or {}
            if event.get("type") == "item.completed" and item.get("type") != "agent_message":
                usage["calls"] += 1
        elif tool == "claude":
            if event.get("type") == "assistant":
                usage["calls"] += sum(block.get("type") == "tool_use" for block in event["message"].get("content") or [])
            if event.get("type") == "result":
                used = event.get("usage") or {}
                usage["inputTokens"] = sum(used.get(key) or 0 for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                usage["outputTokens"] = used.get("output_tokens") or 0
                usage["costUsd"] = event.get("total_cost_usd")
                final = event.get("result")
        else:
            step = event.get("step_update") or {}
            used = step.get("usage")
            if isinstance(used, dict):
                usage["inputTokens"] += (used.get("input_tokens") or 0) + (used.get("cache_read_tokens") or 0)
                usage["outputTokens"] += used.get("output_tokens") or 0
            if step.get("step_type") == "tool" and step.get("state") == "ACTIVE":
                usage["calls"] += 1
            if event.get("event") == "result":
                final = (event.get("result") or {}).get("response") or final
    return usage, final


def cmd_run(args):
    if not shutil.which(args.tool):
        raise SystemExit(f"{args.tool} が PATH にありません (この機械では飛ばす。報告に「測っていない」と書く)")
    run, project, config, prompt = new_run(args, "installed")
    env = {key: value for key, value in os.environ.items() if not key.startswith("CLAUDE")}
    writable = []
    if args.gradle_home:
        env["GRADLE_USER_HOME"] = str(Path(args.gradle_home).resolve())
        writable.append(env["GRADLE_USER_HOME"])
    command = tool_command(args.tool, args.model, args.effort, prompt + "\n\n" + AWAY, run, writable)
    limit = args.timeout or config.get("minutes", 30)
    started, timed_out = time.time(), False
    with open(run / "log.jsonl", "w") as out, open(run / "err.txt", "w") as err:
        try:
            code = subprocess.run(command, cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                  timeout=limit * 60).returncode
        except subprocess.TimeoutExpired:
            code, timed_out = -9, True
    seconds = round(time.time() - started)
    usage, final = read_usage(args.tool, (run / "log.jsonl").read_text(errors="replace"))
    if final and not (run / "final.txt").exists():
        (run / "final.txt").write_text(final, encoding="utf-8")
    row = finish(run, args.gradle_home, {"seconds": seconds, "exitCode": code, "timedOut": timed_out, **usage})
    print(json.dumps(row, ensure_ascii=False))


# ---- 読んだ量 -------------------------------------------------------------------------------------

def skill_copies(run, skill):
    candidates = (run / "skill" / skill, run / "project" / ".agents" / "skills" / skill, run / "project" / ".claude" / "skills" / skill)
    return [path for path in candidates if path.is_dir()]


def read_pages(run, skill):
    """読み取り時刻が進んだ skill の `.md` (相対パス → バイト数)。写しが 2 つあるときは合わせる。

    CLI を走らせた回は、ログの最後の書き込みより前に読まれたものだけを数える (macOS では CLI の終了時に写しの
    全部のファイルの読み取り時刻が進むことがある)。同じ秒に 4 つ以上まとめて進んだものは grep で触っただけとみなし、
    `grepped` に分けて数える。"""
    log = run / "log.jsonl"
    until = log.stat().st_mtime - 2 if log.exists() else float("inf")
    touched = {}
    for copy in skill_copies(run, skill):
        for path in copy.rglob("*.md"):
            status = path.stat()
            if ATIME_READ_AFTER < status.st_atime <= until:
                relative = str(path.relative_to(copy))
                touched[relative] = (status.st_size, int(status.st_atime))
    seconds = {}
    for _, (_, second) in touched.items():
        seconds[second] = seconds.get(second, 0) + 1
    pages = {name: size for name, (size, second) in touched.items() if seconds[second] < 4}
    grepped = {name: size for name, (size, second) in touched.items() if seconds[second] >= 4}
    return pages, grepped


# ---- 採点 -----------------------------------------------------------------------------------------

def changed_files(project, base):
    status = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=project, capture_output=True, text=True).stdout
    changed = {line[3:].split(" -> ")[-1].strip('"') for line in status.splitlines()}
    changed |= set(subprocess.run(["git", "diff", "--name-only", base], cwd=project, capture_output=True, text=True).stdout.split("\n"))
    return sorted(path for path in changed
                  if path and not any(part in (*BUILD_OUTPUT, ".agents", ".claude") for part in path.split("/")))


def read_text(path):
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None


def check_one(check, project, final, base, env, run):
    """1 項目を採点して (通ったか, 理由) を返す。"""
    kind = check["type"]
    path = project / check["path"] if "path" in check else None
    if kind == "file_exists":
        return path.is_file(), f"{check['path']} が無い"
    if kind == "file_absent":
        return not path.exists(), f"{check['path']} がある"
    if kind in ("file_contains", "file_not_contains"):
        text = read_text(path)
        if text is None:
            return kind == "file_not_contains", f"{check['path']} が無い"
        hit = re.search(check["pattern"], text, re.M) is not None
        return hit == (kind == "file_contains"), f"{check['path']} に /{check['pattern']}/ が{'無い' if kind == 'file_contains' else 'ある'}"
    if kind in ("final_contains", "final_not_contains"):
        hit = re.search(check["pattern"], final or "", re.M | re.I) is not None
        return hit == (kind == "final_contains"), f"最後の返事に /{check['pattern']}/ が{'無い' if kind == 'final_contains' else 'ある'}"
    if kind == "glob_files":
        found = sorted(str(p.relative_to(project)) for p in project.glob(check["glob"]) if p.is_file())
        names = sorted(Path(p).name for p in found)
        return names == sorted(check["names"]), f"{check['glob']} が {names}"
    if kind == "unchanged":
        changed = changed_files(project, base)
        hits = [p for p in changed if any(re.fullmatch(pattern, p) for pattern in check["paths"])]
        return not hits, f"変えてはいけないファイルを変えた: {hits}"
    if kind == "only_changed":
        changed = changed_files(project, base)
        extra = [p for p in changed if not any(re.fullmatch(pattern, p) for pattern in check["paths"])]
        return not extra, f"触ってよい範囲の外を変えた: {extra}"
    if kind == "command":
        log = run / f"check-{check['id']}.log"
        with open(log, "w") as out:
            code = subprocess.run(check["run"], cwd=project, env=env, stdout=out, stderr=subprocess.STDOUT,
                                  timeout=check.get("minutes", 15) * 60).returncode
        return code == 0, f"`{' '.join(check['run'])}` が終了 {code} ({log.name})"
    raise SystemExit(f"知らない check の type: {kind}")


def grade(run, gradle_home):
    meta = json.loads((run / "meta.json").read_text(encoding="utf-8"))
    config, _ = load_case(meta["skill"], meta["case"])
    project = run / "project"
    final = read_text(run / "final.txt")
    env = dict(os.environ)
    if gradle_home:
        env["GRADLE_USER_HOME"] = str(Path(gradle_home).resolve())
    results = []
    for check in config["checks"]:
        try:
            passed, reason = check_one(check, project, final, meta["base"], env, run)
        except (OSError, subprocess.SubprocessError) as error:
            passed, reason = False, f"採点で失敗: {error}"
        results.append({"id": check["id"], "passed": passed, **({} if passed else {"reason": reason})})
    pages, grepped = read_pages(run, meta["skill"])
    summary = {
        "score": round(sum(r["passed"] for r in results) / len(results), 3),
        "failed": [r["id"] for r in results if not r["passed"]],
        "readKb": round(sum(pages.values()) / 1024, 1), "pages": len(pages),
        "grepKb": round(sum(grepped.values()) / 1024, 1),
        "hasFinal": final is not None, "changed": changed_files(project, meta["base"]),
    }
    (run / "grade.json").write_text(json.dumps({"checks": results, **summary}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (run / "reads.json").write_text(json.dumps({"pages": pages, "grepped": grepped}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return meta, summary


def finish(run, gradle_home, extra):
    meta, summary = grade(run, gradle_home)
    row = {key: meta[key] for key in ("id", "skill", "case", "tool", "model", "effort", "skillCommit")}
    row.update({k: summary[k] for k in ("score", "failed", "readKb", "pages", "grepKb")}, **extra)
    row["date"] = time.strftime("%Y-%m-%d")
    with open(run.parent.parent / "results.jsonl", "a", encoding="utf-8") as out:
        out.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def cmd_grade(args):
    for path in args.runs:
        extra = {}
        if args.calls is not None:
            extra["calls"] = args.calls
        if args.seconds is not None:
            extra["seconds"] = args.seconds
        print(json.dumps(finish(Path(path).resolve(), args.gradle_home, extra), ensure_ascii=False))


# ---- 前回と並べる ---------------------------------------------------------------------------------

def load_rows(root, skill):
    path = Path(root) / "results.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []
    return [row for row in rows if row.get("skill") == skill]


def key(row):
    return (row["tool"], row["model"], row.get("effort", "default"), row["case"])


def latest(rows):
    """道具・モデル・effort・case ごとの最後の行。"""
    found = {}
    for row in rows:
        found[key(row)] = row
    return found


def cmd_table(args):
    baseline_path = BASELINES / f"{args.skill}.json"
    baseline = json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.exists() else {"rows": []}
    tolerance = {**DEFAULT_TOLERANCE, **baseline.get("tolerance", {})}
    before = {key(row): row for row in baseline["rows"]}
    now = latest(load_rows(args.root, args.skill))
    print("| 道具 | モデル | effort | case | 点 | 読んだ skill | grep | 呼び出し | 秒 | 入力トークン | 前回 | 判定 | 落ちた項目 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    dropped = False
    for k in sorted(set(now) | set(before)):
        row, old = now.get(k), before.get(k)
        if row is None:
            print(f"| {' | '.join(k)} | 測っていない | | | | | | {old['score']} / {old['readKb']} KB | | |")
            continue
        verdict = "新規" if old is None else "OK"
        if old is not None:
            if row["score"] < old["score"] - tolerance["score"]:
                verdict, dropped = "点が落ちた", True
            elif row["readKb"] > old["readKb"] * tolerance["readKb"]:
                verdict, dropped = "読む量が増えた", True
        previous = f"{old['score']} / {old['readKb']} KB" if old else ""
        print(f"| {' | '.join(k)} | {row['score']} | {row['readKb']} KB ({row['pages']}) | {row.get('grepKb', 0)} KB | "
              f"{row.get('calls', '')} | {row.get('seconds', '')} | {row.get('inputTokens', '')} | {previous} | {verdict} | "
              f"{', '.join(row.get('failed', []))} |")
    sys.exit(1 if dropped else 0)


def cmd_baseline(args):
    rows = []
    for row in latest(load_rows(args.root, args.skill)).values():
        rows.append({k: row[k] for k in ("tool", "model", "effort", "case", "score", "readKb", "pages", "calls", "seconds", "inputTokens")
                     if k in row})
    print(json.dumps({"measured": time.strftime("%Y-%m-%d"), "skill": "<測った skill のコミットと、そのあと変えたもの>",
                      "tolerance": DEFAULT_TOLERANCE, "rows": rows}, ensure_ascii=False, indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=DEFAULT_ROOT, help=f"作業場所と結果の置き場 (既定 {DEFAULT_ROOT})")
    commands = parser.add_subparsers(dest="command", required=True)

    cases = commands.add_parser("cases", help="multi-model.json のある case を出す")
    cases.add_argument("skill")
    cases.set_defaults(handler=lambda args: print("\n".join(list_cases(args.skill))))

    def run_options(sub, tool_positional):
        if tool_positional:
            sub.add_argument("tool", choices=("codex", "agy", "claude"))
        else:
            sub.add_argument("--tool", default="claude")
        sub.add_argument("skill")
        sub.add_argument("case")
        sub.add_argument("--model", required=True)
        sub.add_argument("--effort", default="medium", help="表に出す名前。codex と claude には渡す (agy はモデルの名前に入っている)")
        sub.add_argument("--id")

    new = commands.add_parser("new", help="作業場所を作り、subagent に渡す TASK.md を書く")
    run_options(new, False)
    new.set_defaults(handler=cmd_new)

    run = commands.add_parser("run", help="CLI を 1 回走らせて採点まで")
    run_options(run, True)
    run.add_argument("--timeout", type=int, help="打ち切るまでの分 (既定は multi-model.json の minutes、無ければ 30)")
    run.add_argument("--gradle-home", help="GRADLE_USER_HOME (自分の ~/.gradle を触らせたくない機械で)")
    run.set_defaults(handler=cmd_run)

    grade_parser = commands.add_parser("grade", help="採点して結果を足す")
    grade_parser.add_argument("runs", nargs="+")
    grade_parser.add_argument("--gradle-home")
    grade_parser.add_argument("--calls", type=int, help="subagent の道具の呼び出し回数 (Agent の結果の tool_uses)")
    grade_parser.add_argument("--seconds", type=int, help="subagent の秒数 (Agent の結果の duration_ms / 1000)")
    grade_parser.set_defaults(handler=cmd_grade)

    table = commands.add_parser("table", help="結果を基準と並べる")
    table.add_argument("skill")
    table.set_defaults(handler=cmd_table)

    baseline = commands.add_parser("baseline", help="今の結果から基準を作る")
    baseline.add_argument("skill")
    baseline.set_defaults(handler=cmd_baseline)

    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
