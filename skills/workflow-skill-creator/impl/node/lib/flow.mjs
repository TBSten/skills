// flow.mjs: エントリーポイントを「1 行 1 工程」で書くための層 (wf.mjs の上に載る)。
// このファイルは手で編集しない。更新は workflow-skill-creator の scaffold.sh --update-lib で行う。
//
// エントリーポイントから使う関数 (flow:begin〜flow:end の間に、1 行 1 工程で書く):
//   await setup({ description })
//       標準の引数を処理し、聞き方を決めて疎通確認する。固有の引数は steps/args.mjs の export const options
//       (node:util の parseArgs の形) で足す。解析した引数は args() で読める
//   await step("ID")
//       script で進める工程を実行する。本体は steps/<ID>.mjs の export function run(params) (async でもよい)
//   await ask("ID")
//       agent に聞く工程を実行する。本体の置き方は step と同じで、中で wf.mjs の ask を呼ぶ
//       (step の工程が ask を呼ぶと 2 で終わる。聞く工程は必ず ask と書く)
//   finish(result)
//       結果の JSON を stdout の最後の行に出して 0 で終わる。
//       result を省くと、最後に動いた工程が返した object、無ければ workDir()/result.json、それも無ければ { status: "done" } を出す
//   分岐は「if (条件の関数()) await step("ID");」と書く。条件の関数は、その値を作る工程のファイルに置く
// 工程のファイル (steps/<ID>.mjs) に書くもの:
//   export function run(params)                       工程の本体。失敗は例外で表す (失敗したら lib が agent に相談する)
//   export const desc = "何をする工程か";             失敗時の相談に使う (省ける)
//   export const params = { NAME: [値, "正規表現"] };  agent が変えてよい値 (省ける)。値を引数から決めるときは (args) => args.base と書く
//   export const skippable = true;                    飛ばしても後の工程が成り立つときだけ (省ける)
//   retry_with で直った param は、その工程の run(params) にしか渡らない。後の工程でも使う値は workDir() に書き残す
//   工程の中の出力は process.stderr に出す (stdout の最後の行を結果の JSON にするため)

import fs from "node:fs";
import path from "node:path";
import * as wf from "./wf.mjs";

const stepsUrl = (name) => new URL(`../steps/${name}.mjs`, import.meta.url);
const fail = (msg) => {
  process.stderr.write(`[ask] ERROR: ${msg}\n`);
  process.exit(2);
};
let parsed = null;
let last = null;

export async function setup({ description = "", argv } = {}) {
  const url = stepsUrl("args");
  const options = fs.existsSync(url) ? ((await import(url)).options ?? {}) : {};
  parsed = wf.setup({ description, options, ...(argv ? { argv } : {}) });
  fs.rmSync(path.join(wf.workDir(), "result.json"), { force: true }); // 前回の実行の結果を finish が拾わないようにする
  return parsed;
}

export function args() {
  if (!parsed) fail("args() より先に setup を呼ぶ");
  return parsed;
}

async function runStep(kind, id) {
  const url = stepsUrl(id);
  if (!fs.existsSync(url)) fail(`工程のファイル steps/${id}.mjs が無い`);
  const mod = await import(url);
  if (typeof mod.run !== "function") fail(`工程 ${id}: steps/${id}.mjs に export function run(params) が無い`);
  const params = Object.fromEntries(Object.entries(mod.params ?? {}).map(
    ([name, [value, pattern]]) => [name, [typeof value === "function" ? value(args()) : value, pattern]]));
  const result = await wf.step(id, mod.run, { desc: mod.desc ?? "", params, skippable: Boolean(mod.skippable), kind });
  if (result && typeof result === "object") last = result;
  return result;
}

export const step = (id) => runStep("script", id);
export const ask = (id) => runStep("ask", id);

export function finish(result) {
  let out = result ?? last;
  if (!out) {
    const f = path.join(wf.workDir(), "result.json");
    out = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf8")) : { status: "done" };
  }
  // 途中の行から呼ばれても後ろの工程に進まないよう、書き切ってからその場で終わる
  const buf = Buffer.from(`${JSON.stringify(out)}\n`);
  for (let off = 0; off < buf.length; ) {
    try {
      off += fs.writeSync(1, buf, off);
    } catch (e) {
      if (e.code !== "EAGAIN") throw e;
    }
  }
  process.exit(0);
}
