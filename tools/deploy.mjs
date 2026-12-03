// Build Drive-In and sideload it to one or more Rokus in developer mode, then confirm it is running.
// Usage: node tools/deploy.mjs ROKU_IP [ROKU_IP ...]      (or: npm run deploy -- ROKU_IP ...)
// The dev password comes from ROKU_PASSWORD or a hidden prompt; it is never stored.
import { rokuDeploy } from "roku-deploy";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

const hosts = process.argv.slice(2);
if (!hosts.length) {
  console.error("usage: npm run deploy -- ROKU_IP [ROKU_IP ...]");
  process.exit(2);
}

const green = (s) => `\x1b[32m${s}\x1b[0m`;
const red = (s) => `\x1b[31m${s}\x1b[0m`;
const bold = (s) => `\x1b[1m${s}\x1b[0m`;
const manifest = Object.fromEntries(
  readFileSync("roku/manifest", "utf8").split("\n").filter((l) => l.includes("=")).map((l) => l.split("=", 2)),
);
const version = `${manifest.major_version}.${manifest.minor_version}.${manifest.build_version}`;

// 1. build (quiet unless it fails)
process.stdout.write("building… ");
try {
  execFileSync("npx", ["bsc"], { stdio: "pipe" });
  console.log("ok");
} catch (e) {
  console.log(red("FAILED"));
  console.error(String(e.stdout || "") + String(e.stderr || ""));
  process.exit(1);
}

// 2. password, typed without echo
async function askHidden(prompt) {
  if (!process.stdin.isTTY) {
    return readFileSync(0, "utf8").trim();
  }
  process.stdout.write(prompt);
  process.stdin.setRawMode(true);
  process.stdin.resume();
  process.stdin.setEncoding("utf8");
  return new Promise((resolve) => {
    let s = "";
    process.stdin.on("data", (ch) => {
      if (ch === "\r" || ch === "\n" || ch === "\u0004") {
        process.stdin.setRawMode(false);
        process.stdin.pause();
        process.stdout.write("\n");
        resolve(s);
      } else if (ch === "\u0003") {
        process.stdout.write("\n");
        process.exit(130);
      } else if (ch === "\u007f") {
        s = s.slice(0, -1);
      } else {
        s += ch;
      }
    });
  });
}
const password = process.env.ROKU_PASSWORD || (await askHidden("Roku dev password: "));

// 3. install on each box, then ask the box what is running
async function ecp(host, path) {
  try {
    const r = await fetch(`http://${host}:8060${path}`, { signal: AbortSignal.timeout(4000) });
    return await r.text();
  } catch {
    return "";
  }
}
const tag = (xml, name) => (xml.match(new RegExp(`<${name}>([^<]*)<`)) || [])[1] || "";

const results = [];
for (const host of hosts) {
  const info = await ecp(host, "/query/device-info");
  const model = tag(info, "friendly-model-name") || tag(info, "model-name") || "Roku";
  process.stdout.write(`installing Drive-In ${version} on ${model} (${host})… `);
  try {
    await rokuDeploy.deploy({
      host, password, rootDir: "build/staging", stagingDir: "build/deploy-staging",
      files: ["**/*"], outDir: "build/out", outFile: "drive-in",
    });
  } catch (e) {
    const msg = /401|unauthori/i.test(e.message) ? "wrong dev password"
      : /ECONNREFUSED|ETIMEDOUT|EHOSTUNREACH|fetch failed/i.test(e.message) ? "can't reach it (is developer mode on, same network?)"
      : e.message;
    console.log(red("FAILED"));
    results.push({ host, model, ok: false, msg });
    continue;
  }
  console.log("ok");
  // give the box a moment to launch the app, then check
  let running = "";
  for (let i = 0; i < 8 && !running; i++) {
    await new Promise((r) => setTimeout(r, 1000));
    const app = await ecp(host, "/query/active-app");
    const m = app.match(/<app id="dev"[^>]*>([^<]*)</);
    if (m) running = m[1];
  }
  results.push({ host, model, ok: true, running });
}

// 4. outcome
console.log("");
for (const r of results) {
  if (!r.ok) {
    console.log(red(bold(`✗ ${r.model} ${r.host}: NOT installed — ${r.msg}`)));
  } else if (r.running) {
    console.log(green(bold(`✓ ${r.model} ${r.host}: Drive-In ${version} installed and running on the TV`)));
  } else {
    console.log(green(bold(`✓ ${r.model} ${r.host}: Drive-In ${version} installed`)) + " — not on screen yet; open it from the end of the channel list");
  }
}
const failed = results.filter((r) => !r.ok).length;
if (!failed) console.log(`\nplug in the movie drive. debug log: nc ${hosts[0]} 8085`);
process.exit(failed ? 1 : 0);
