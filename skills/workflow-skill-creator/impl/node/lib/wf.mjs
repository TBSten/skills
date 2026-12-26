// wf.mjs: ワークフロー CLI の Node.js 実装 (workflow-skill-creator の references/spec/workflow-cli.md を満たす)。
// 生成した skill の scripts/lib/ にコピーして import する。Node.js 18 以上、依存パッケージなし。
// このファイルは手で編集しない。更新は workflow-skill-creator の scaffold.sh --update-lib で行う。
//
// エントリーポイントは lib/flow.mjs の setup / step / ask / finish で書く (使い方は flow.mjs の冒頭)。
// このファイルはその下の層で、工程 (steps/) からは ask / run / workDir を使う。
//
// 下の層の関数 (flow.mjs が使う。直接呼んでもよい):
//   const args = setup({ description, options: { "dry-run": { type: "boolean" } } })
//       標準の引数を処理し、聞き方を決めて疎通確認する。固有の引数は options (node:util の parseArgs の形) で足す
//   await step("collect", fn, { desc, params: { LIMIT: ["20", "^[0-9]+$"] }, skippable: false })
//       工程を実行する。fn(params) を呼び (async でもよい)、失敗 (例外) したら agent に相談する
//   done({ status: "done", ... })
//       結果の JSON を stdout の最後の行に出して 0 で終わる
// 工程 (steps/) から使う関数:
//   ask("ID", "schemas/x.json", "質問本文", { noContext: false }) -> object
//       答えを返す。答えを得られなければ AskFailed を投げ、CLI は 4 で終わる
//   run(["git", "log", ...]) -> string
//       コマンドを実行して stdout を返す。失敗したら stderr 付きの例外を投げる (相談に stderr が渡る)
//   workDir() -> string

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { parseArgs } from "node:util";

const MIN_CLAUDE_VERSION = "2.1.132";
const PRESETS = "{CLAUDE_DEFAULT} {CLAUDE_FORK} {CLAUDE_NO_CONTEXT} {HUMAN} {PARENT} {FIXTURE:dir}";

export class AskFailed extends Error {}

const S = { mode: "", spec: "", command: "", commandNoContext: "", fixtureDir: "", claudePreset: false, runId: "", stateDir: ".wf", stepSeq: 0, kind: "" };

const envInt = (name, def) => {
  const v = Number.parseInt(process.env[name] ?? "", 10);
  return Number.isNaN(v) ? def : v;
};
const log = (msg) => process.stderr.write(`[ask] ${msg}\n`);
const err = (msg) => process.stderr.write(`[ask] ERROR: ${msg}\n`);
const sleepSync = (sec) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, sec * 1000);
const shq = (s) => `'${String(s).replace(/'/g, "'\\''")}'`;

export const workDir = () => path.join(S.stateDir, "work");

// ---- 聞き方 ----

function presetCommand(kind) {
  const resume = kind === "fork" ? ' --resume "$CLAUDE_CODE_SESSION_ID" --fork-session' : "";
  // 出力は claude の JSON のまま {OUTPUT_FILE} に書き、.result の取り出しはライブラリがする (jq を要らなくする)
  return `claude -p${resume} --output-format json --allowedTools Read,Grep,Glob < {PROMPT_FILE} > {OUTPUT_FILE}`;
}

const versionTuple = (v) => (v.match(/\d+/g) ?? []).slice(0, 3).map(Number);
function versionGe(a, b) {
  const x = versionTuple(a), y = versionTuple(b);
  for (let i = 0; i < 3; i++) {
    if ((x[i] ?? 0) !== (y[i] ?? 0)) return (x[i] ?? 0) > (y[i] ?? 0);
  }
  return true;
}

function canFork() {
  if (!process.env.CLAUDE_CODE_SESSION_ID) return false;
  const r = spawnSync("claude", ["--version"], { encoding: "utf8", timeout: 30000 });
  const v = (r.stdout ?? "").trim().split(/\s+/)[0] ?? "";
  return v !== "" && versionGe(v, MIN_CLAUDE_VERSION);
}

function requireCmd(...cmds) {
  for (const c of cmds) {
    if (spawnSync(c, ["--version"], { stdio: "ignore" }).error) {
      err(`${c} が見つからない。インストールするか、--ask-command で別の聞き方を指定する`);
      process.exit(2);
    }
  }
}

export function presetsText() {
  return [
    "{CLAUDE_DEFAULT}     呼び出し元セッションを fork できれば {CLAUDE_FORK}、できなければ {CLAUDE_NO_CONTEXT}",
    `{CLAUDE_FORK}        ${presetCommand("fork")}`,
    `{CLAUDE_NO_CONTEXT}  ${presetCommand("no-context")}`,
    "{HUMAN}              端末で人に聞く (- でも同じ)",
    "{PARENT}             ASK 行を出し、呼び出し元の agent が out.json を書くのを待つ",
    "{FIXTURE:dir}        dir/ID.json を答えとして返す (テスト用)",
  ].join("\n");
}

function initAsk(specArg) {
  let spec = specArg ?? "";
  let source = "flag";
  if (!spec) {
    if (process.env.WF_ASK_COMMAND) {
      spec = process.env.WF_ASK_COMMAND;
      source = "env";
    } else {
      source = "auto";
      if (process.env.CLAUDE_CODE_SESSION_ID || process.env.CLAUDECODE === "1") spec = "{CLAUDE_DEFAULT}";
      else if (process.stdin.isTTY && process.stderr.isTTY) spec = "{HUMAN}";
      else {
        err("agent への聞き方を決められない。--ask-command か WF_ASK_COMMAND を指定する (例: --ask-command='{CLAUDE_DEFAULT}')");
        process.exit(2);
      }
    }
  }
  S.spec = spec;
  if (spec === "{HUMAN}" || spec === "-") S.mode = "human";
  else if (spec === "{PARENT}") S.mode = "parent";
  else if (spec.startsWith("{FIXTURE:") && spec.endsWith("}")) {
    S.mode = "fixture";
    S.fixtureDir = spec.slice("{FIXTURE:".length, -1);
    if (!fs.existsSync(S.fixtureDir) || !fs.statSync(S.fixtureDir).isDirectory()) {
      err(`fixture のディレクトリが無い: ${S.fixtureDir}`);
      process.exit(2);
    }
  } else if (["{CLAUDE_DEFAULT}", "{CLAUDE_FORK}", "{CLAUDE_NO_CONTEXT}"].includes(spec)) {
    S.mode = "command";
    S.claudePreset = true;
    requireCmd("claude");
    S.commandNoContext = presetCommand("no-context");
    if (spec === "{CLAUDE_NO_CONTEXT}") S.command = S.commandNoContext;
    else if (canFork()) S.command = presetCommand("fork");
    else if (spec === "{CLAUDE_FORK}") {
      err(`fork できない。CLAUDE_CODE_SESSION_ID が無いか、claude が ${MIN_CLAUDE_VERSION} より古い`);
      process.exit(2);
    } else {
      log("呼び出し元のセッションを fork できないので、文脈なしで聞く (CLAUDE_CODE_SESSION_ID が無いか claude が古い)");
      S.command = S.commandNoContext;
    }
  } else if (spec.startsWith("{") && spec.endsWith("}")) {
    err(`知らないプリセット: ${spec} (使えるもの: ${PRESETS})`);
    process.exit(2);
  } else {
    S.mode = "command";
    S.command = S.commandNoContext = spec;
  }
  if (S.mode === "command" && !S.command.includes("{OUTPUT_FILE}")) {
    err("ask-command に {OUTPUT_FILE} が無い。答えの JSON を {OUTPUT_FILE} に書くコマンドにする");
    process.exit(2);
  }
  fs.mkdirSync(path.join(S.stateDir, "asks", S.runId), { recursive: true });
  log(`mode=${S.mode} source=${source} spec=${spec} run=${S.runId}`);
  if (S.mode === "command") log(`command: ${S.command}`);
}

// ---- 答えの検証 ----

function typeOk(t, v) {
  switch (t) {
    case "object": return v !== null && typeof v === "object" && !Array.isArray(v);
    case "array": return Array.isArray(v);
    case "string": return typeof v === "string";
    case "boolean": return typeof v === "boolean";
    case "integer": return Number.isInteger(v);
    case "number": return typeof v === "number";
    default: return true;
  }
}

/** schema の一部 (type required enum pattern properties additionalProperties:false) で検査し、問題を返す。 */
export function validate(value, schema, p = "答え") {
  const problems = [];
  if (schema.type && !typeOk(schema.type, value)) problems.push(`${p} は ${schema.type} にする`);
  if (schema.enum && !schema.enum.some((e) => JSON.stringify(e) === JSON.stringify(value))) {
    problems.push(`${p} は ${schema.enum.map((e) => JSON.stringify(e)).join(", ")} のどれかにする`);
  }
  if (schema.pattern && typeof value === "string" && !new RegExp(schema.pattern).test(value)) {
    problems.push(`${p} は正規表現 ${schema.pattern} に合う文字列にする`);
  }
  if (typeOk("object", value)) {
    for (const k of schema.required ?? []) if (!(k in value)) problems.push(`必須キー ${p}.${k} が無い`);
    const props = schema.properties ?? {};
    for (const [k, sub] of Object.entries(props)) if (k in value) problems.push(...validate(value[k], sub, `${p}.${k}`));
    if (schema.additionalProperties === false) {
      for (const k of Object.keys(value)) if (!(k in props)) problems.push(`${p} に知らないキー ${k} がある`);
    }
  }
  return problems;
}

function parseAnswer(text) {
  try {
    return JSON.parse(text);
  } catch {
    return JSON.parse(text.split("\n").filter((l) => !l.trim().startsWith("```")).join("\n"));
  }
}

// ---- 質問 ----

function buildPrompt(d, feedback) {
  let s =
    "あなたは workflow script から呼び出された回答役の agent である。\n" +
    "- ワークフローや script を自分で実行しない。下の質問に答えることだけが仕事である\n" +
    "- 必要ならファイルを読んでよいが、ファイルを変更しない\n" +
    "- 答えは下の JSON Schema に合う JSON だけを出力する。説明文やコードフェンスは付けない\n";
  const ctx = process.env.WF_CONTEXT_FILE;
  if (ctx && fs.existsSync(ctx)) s += `\n## 背景\n\n${fs.readFileSync(ctx, "utf8")}`;
  s += `\n## 質問\n\n${fs.readFileSync(path.join(d, "question.md"), "utf8")}`;
  s += `\n## 答えの JSON Schema\n\n${fs.readFileSync(path.join(d, "schema.json"), "utf8")}`;
  if (feedback) s += `\n## 前回の答えの問題\n\n${feedback}\n`;
  return s;
}

function subst(tmpl, d, id) {
  const map = { PROMPT_FILE: path.join(d, "prompt.md"), SCHEMA_FILE: path.join(d, "schema.json"), OUTPUT_FILE: path.join(d, "out.json"), ASK_DIR: d };
  for (const [k, v] of Object.entries(map)) tmpl = tmpl.split(`{${k}}`).join(shq(v));
  return tmpl.split("{ASK_ID}").join(id);
}

function readTtyLine() {
  const fd = fs.openSync("/dev/tty", "r");
  const buf = Buffer.alloc(1);
  let line = "";
  try {
    while (fs.readSync(fd, buf, 0, 1, null) === 1) {
      const c = buf.toString();
      if (c === "\n") break;
      line += c;
    }
  } finally {
    fs.closeSync(fd);
  }
  return line;
}

// claude -p --output-format json の出力から .result を取り出して out に書き直す。is_error なら失敗
function extractClaudeResult(out) {
  let data;
  try {
    data = JSON.parse(fs.readFileSync(out, "utf8"));
  } catch {
    return false;
  }
  if (data.is_error) {
    log(`claude returned an error: ${data.result ?? ""}`);
    return false;
  }
  fs.writeFileSync(out, String(data.result ?? ""));
  return true;
}

function dispatch(d, id, noContext) {
  const timeout = envInt("WF_ASK_TIMEOUT", 600);
  const out = path.join(d, "out.json");
  if (S.mode === "command") {
    const cmd = subst(noContext ? S.commandNoContext : S.command, d, id);
    const logFd = fs.openSync(path.join(d, "command.log"), "w");
    try {
      const r = spawnSync("bash", ["-o", "pipefail", "-c", cmd], { stdio: ["ignore", logFd, logFd], timeout: timeout * 1000 });
      if (r.status !== 0) return false;
      return S.claudePreset ? extractClaudeResult(out) : true;
    } finally {
      fs.closeSync(logFd);
    }
  }
  if (S.mode === "fixture") {
    if (id === "_preflight") {
      fs.writeFileSync(out, '{"ok": true}\n');
      return true;
    }
    const src = path.join(S.fixtureDir, `${id}.json`);
    if (!fs.existsSync(src)) {
      err(`fixture が無い: ${src}`);
      return false;
    }
    fs.copyFileSync(src, out);
    return true;
  }
  if (S.mode === "human") {
    try {
      fs.writeFileSync("/dev/tty", `\n===== 質問 (${id}) =====\n${fs.readFileSync(path.join(d, "prompt.md"), "utf8")}\n答えの JSON を 1 行で入力する: `);
      fs.writeFileSync(out, `${readTtyLine()}\n`);
      return true;
    } catch {
      err("端末が無いので人に聞けない");
      return false;
    }
  }
  if (S.mode === "parent") {
    const pending = path.join(d, "pending");
    fs.writeFileSync(pending, `${process.pid}\n`);
    process.stderr.write(`ASK ${id}: ${path.join(d, "prompt.md")} を読み、答えの JSON を ${out} に書く\n`);
    const interval = envInt("WF_ASK_POLL_INTERVAL", 2);
    try {
      for (let waited = 0; waited < timeout; waited += interval) {
        if (fs.existsSync(out) && fs.statSync(out).size > 0) {
          try {
            JSON.parse(fs.readFileSync(out, "utf8"));
            return true;
          } catch { /* 書きかけ */ }
        }
        sleepSync(interval);
      }
      return false;
    } finally {
      fs.rmSync(pending, { force: true });
    }
  }
  return false;
}

/** agent に聞き、検証を通った答えを返す。答えを得られなければ AskFailed を投げる。 */
export function ask(id, schemaFile, question, { noContext = false } = {}) {
  if (!S.mode) {
    err("ask より先に setup を呼ぶ");
    process.exit(2);
  }
  if (!/^[A-Za-z0-9_.-]+$/.test(id)) {
    err(`ask: ID は英数字と _ . - だけにする: '${id}'`);
    process.exit(2);
  }
  if (S.kind === "script") {
    err(`step の工程が ask (${id}) を呼んだ。エントリーポイントで、その工程を ask(...) と書く`);
    process.exit(2);
  }
  let schema;
  try {
    schema = JSON.parse(fs.readFileSync(schemaFile, "utf8"));
  } catch {
    err(`ask: schema ファイルが無いか JSON として読めない: ${schemaFile}`);
    process.exit(2);
  }
  const runDir = path.join(S.stateDir, "asks", S.runId);
  const seq = fs.readdirSync(runDir, { withFileTypes: true }).filter((e) => e.isDirectory()).length + 1;
  const d = path.resolve(runDir, `${String(seq).padStart(3, "0")}-${id}`);
  fs.mkdirSync(d, { recursive: true });
  fs.writeFileSync(path.join(d, "schema.json"), `${JSON.stringify(schema, null, 2)}\n`);
  fs.writeFileSync(path.join(d, "question.md"), question.endsWith("\n") ? question : `${question}\n`);
  const retries = envInt("WF_ASK_RETRIES", 2);
  let feedback = "";
  for (let attempt = 1; attempt <= retries + 1; attempt++) {
    fs.writeFileSync(path.join(d, "prompt.md"), buildPrompt(d, feedback));
    for (const n of ["out.json", "answer.json"]) fs.rmSync(path.join(d, n), { force: true });
    if (dispatch(d, id, noContext)) {
      const outPath = path.join(d, "out.json");
      const text = fs.existsSync(outPath) ? fs.readFileSync(outPath, "utf8") : "";
      if (!text.trim()) feedback = "答えが空だった。JSON だけを出力する";
      else {
        let answer;
        try {
          answer = parseAnswer(text);
        } catch {
          feedback = "答えが JSON として読めなかった。説明文を付けず JSON だけを出力する";
        }
        if (answer !== undefined) {
          fs.writeFileSync(path.join(d, "answer.json"), `${JSON.stringify(answer, null, 2)}\n`);
          const problems = validate(answer, { type: "object", ...schema });
          if (problems.length === 0) {
            log(`answered: ${id} (${d})`);
            return answer;
          }
          feedback = problems.join("\n");
        }
      }
    } else {
      feedback = "前回は答えを受け取れなかった (コマンドの失敗かタイムアウト)";
    }
    log(`attempt ${attempt} failed: ${id}: ${feedback.replace(/\n/g, " ")}`);
  }
  err(`agent から有効な答えを得られなかった: ${id} (記録: ${d})`);
  throw new AskFailed(id);
}

function preflight() {
  if (S.mode === "human" || S.mode === "parent") {
    log(`preflight: mode=${S.mode} なので省略`);
    return;
  }
  const schema = path.join(S.stateDir, "asks", S.runId, "_preflight-schema.json");
  fs.writeFileSync(schema, '{"type":"object","required":["ok"],"properties":{"ok":{"enum":[true]}}}\n');
  const saved = process.env.WF_ASK_RETRIES;
  process.env.WF_ASK_RETRIES = "0";
  try {
    ask("_preflight", schema, '疎通確認である。{"ok": true} とだけ答える。', { noContext: true });
  } catch (e) {
    if (!(e instanceof AskFailed)) throw e;
    err(`preflight: ask-command が動かない。${S.stateDir}/asks/${S.runId}/*-_preflight/command.log を見る`);
    process.exit(4);
  } finally {
    fs.rmSync(schema, { force: true });
    if (saved === undefined) delete process.env.WF_ASK_RETRIES;
    else process.env.WF_ASK_RETRIES = saved;
  }
  log("preflight: OK");
}

// ---- エントリーポイント向け ----

function usage(description, options) {
  const extra = Object.entries(options).map(([k, o]) => `  --${k}${o.type === "string" ? "=VALUE" : ""}`).join("\n");
  return `Usage: ${path.basename(process.argv[1] ?? "workflow")} [options]
${description ? `\n${description}\n` : ""}
Options:
  --ask-command=CMD   agent への聞き方。省略時は実行環境から自動で選ぶ
                      プリセット: ${PRESETS}
                      独自コマンド: {PROMPT_FILE} を読み、答えの JSON を {OUTPUT_FILE} に書くコマンド
  --context-file=FILE 毎回の質問に付ける背景 (ユーザの意図、ここまでに決まったこと)
  --state-dir=DIR     状態とログの置き場 (既定: .wf)
  --list-presets      プリセットの展開後のコマンドを表示して終了
  -h, --help          この説明を表示
${extra}
Exit codes:
  0 完了 / 1 エラー / 2 使い方の誤り / 4 agent から有効な答えを得られなかった / 5 ワークフローの直しが要る
`;
}

/** 標準の引数を処理し、聞き方を決めて疎通確認する。固有の引数は options (parseArgs の形) で足す。 */
export function setup({ description = "", options = {}, argv = process.argv.slice(2) } = {}) {
  let values;
  try {
    ({ values } = parseArgs({
      args: argv,
      options: {
        "ask-command": { type: "string" },
        "context-file": { type: "string" },
        "state-dir": { type: "string" },
        "list-presets": { type: "boolean" },
        help: { type: "boolean", short: "h" },
        ...options,
      },
      allowPositionals: false,
    }));
  } catch (e) {
    err(`${e.message} (--help で使い方を見る)`);
    process.exit(2);
  }
  if (values.help) {
    process.stdout.write(usage(description, options));
    process.exit(0);
  }
  if (values["list-presets"]) {
    process.stdout.write(`${presetsText()}\n`);
    process.exit(0);
  }
  if (values["context-file"]) process.env.WF_CONTEXT_FILE = values["context-file"];
  if (values["state-dir"]) process.env.WF_STATE_DIR = values["state-dir"];
  S.stateDir = process.env.WF_STATE_DIR || ".wf";
  const now = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  S.runId = process.env.WF_RUN_ID ||
    `${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}-${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}-${process.pid}`;
  initAsk(values["ask-command"]);
  preflight();
  fs.mkdirSync(workDir(), { recursive: true });
  fs.mkdirSync(path.join(S.stateDir, "steps", S.runId), { recursive: true });
  return values;
}

/** コマンドを実行して stdout を返す。失敗したら stderr 付きの例外を投げる。 */
export function run(cmd, opts = {}) {
  const r = spawnSync(cmd[0], cmd.slice(1), { encoding: "utf8", ...opts });
  if (r.status !== 0) throw new Error(`command failed (exit ${r.status}): ${cmd.join(" ")}\n${r.stderr ?? ""}${r.error ?? ""}`);
  return r.stdout;
}

function recoverSchema(actions, params) {
  const properties = { action: { enum: actions }, reason: { type: "string" }, fix_hint: { type: "string" } };
  const names = Object.keys(params);
  if (names.length > 0) {
    properties.params = {
      type: "object",
      additionalProperties: false,
      properties: Object.fromEntries(names.map((k) => [k, { type: "string", pattern: params[k][1] }])),
    };
  }
  return { type: "object", required: ["action", "reason"], properties };
}

/** 工程を実行する。失敗したら agent に相談し、その答えに従う。fn の戻り値を返す (skip なら null)。 */
export async function step(id, fn, { desc = "", params = {}, skippable = false, kind = "" } = {}) {
  if (!/^[A-Za-z0-9_.-]+$/.test(id)) {
    err(`step: 工程 ID は英数字と _ . - だけにする: '${id}'`);
    process.exit(2);
  }
  const values = {};
  for (const [name, [value, pattern]] of Object.entries(params)) {
    if (!new RegExp(pattern).test(value)) {
      err(`step ${id}: param ${name} の値 '${value}' が ${pattern} に合わない`);
      process.exit(2);
    }
    values[name] = value;
  }
  S.stepSeq += 1;
  const sdir = path.join(S.stateDir, "steps", S.runId, `${String(S.stepSeq).padStart(3, "0")}-${id}`);
  fs.mkdirSync(sdir, { recursive: true });
  const status = (s) => fs.writeFileSync(path.join(sdir, "status"), `${s}\n`);
  const maxConsults = envInt("WF_RECOVER_MAX", 2);
  let consults = 0;
  for (let attempt = 1; ; attempt++) {
    const logFile = path.join(sdir, `attempt-${attempt}.log`);
    log(`step ${id} (attempt ${attempt})`);
    try {
      if (process.env.WF_FAIL_STEP === id && attempt === 1) throw new Error(`injected failure (WF_FAIL_STEP=${id})`);
      S.kind = kind;
      let result;
      try {
        result = await fn({ ...values });
      } finally {
        S.kind = "";
      }
      status("done");
      return result;
    } catch (e) {
      if (e instanceof AskFailed) {
        status("failed");
        err(`工程 ${id} で agent から有効な答えを得られなかった`);
        process.exit(4);
      }
      const text = `${e?.stack ?? e}\n`;
      fs.writeFileSync(logFile, text);
      process.stderr.write(text);
    }
    if (consults >= maxConsults) {
      status("failed");
      err(`工程 ${id} が失敗し、相談の上限 (${maxConsults} 回) に達した (記録: ${sdir})`);
      process.exit(1);
    }
    consults += 1;
    const actions = ["retry", ...(Object.keys(params).length ? ["retry_with"] : []), "abort", "fix_workflow", ...(skippable ? ["skip"] : [])];
    const schemaFile = path.join(sdir, "recover-schema.json");
    fs.writeFileSync(schemaFile, `${JSON.stringify(recoverSchema(actions, params), null, 2)}\n`);
    const plist = Object.entries(params).map(([k, [, pat]]) => `- ${k} = '${values[k]}' (許す形: ${pat})`).join("\n") || "  (なし)";
    const tail = fs.readFileSync(logFile, "utf8").split("\n").slice(-50).join("\n");
    const question = `ワークフローの工程が失敗した。どうするかを決める。

- 工程: ${id}
- 何をする工程か: ${desc || "(説明なし)"}
- 何回目の実行か: ${attempt} (相談はあと ${maxConsults - consults} 回)
- 失敗した処理: ${fn.name || "(無名関数)"}
- 作業ディレクトリ: ${workDir()}
- 変えてよい値 (params):
${plist}

### エラー (末尾)

\`\`\`
${tail}
\`\`\`

### 選べる action

- retry: 同じ値でやり直す (一時的な失敗のとき)
- retry_with: params を変えてやり直す (値が原因のとき。params に変える値を書く)
- skip: この工程を飛ばす (飛ばしてよい工程のときだけ選べる)
- abort: ワークフローを止める (続けても意味がないとき)
- fix_workflow: ワークフローの script を直す必要がある (前提の想定違い・バグ)。fix_hint に直し方を書く
`;
    let answer;
    try {
      answer = ask(`recover-${id}`, schemaFile, question);
    } catch (e) {
      if (!(e instanceof AskFailed)) throw e;
      status("failed");
      err(`工程 ${id} の相談で agent から有効な答えを得られなかった`);
      process.exit(4);
    }
    log(`recover ${id}: ${answer.action} (${answer.reason ?? ""})`);
    if (answer.action === "retry_with") {
      for (const [k, v] of Object.entries(answer.params ?? {})) if (k in values) values[k] = v;
    } else if (answer.action === "skip") {
      status("skipped");
      process.stderr.write(`[step] skipped ${id}\n`);
      return null;
    } else if (answer.action === "abort") {
      status("failed");
      err(`工程 ${id}: agent が中断を選んだ`);
      process.exit(1);
    } else if (answer.action === "fix_workflow") {
      status("failed");
      const diag = path.resolve(S.stateDir, "diagnosis.json");
      fs.writeFileSync(diag, `${JSON.stringify({ step: id, error: tail, reason: answer.reason ?? "", fix_hint: answer.fix_hint ?? "" }, null, 2)}\n`);
      process.stderr.write(`NEEDS_FIX ${diag}\n`);
      process.exit(5);
    }
  }
}

/** 結果の JSON を stdout の最後の行に出して 0 で終わる。 */
export function done(result) {
  process.stdout.write(`${JSON.stringify(result)}\n`, () => process.exit(0));
}
