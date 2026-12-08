// Build a signed Drive-In package for the Roku Channel Store, on a Roku in developer mode that holds
// the signing key. Usage:
//   npm run package -- ROKU_IP                       sign with the key already on that box
//   npm run package -- ROKU_IP --rekey OLD.pkg       first put the key from an earlier signed package on it
// Both passwords are typed at a hidden prompt (or ROKU_PASSWORD / ROKU_SIGNING_PASSWORD) and never stored.
// The .pkg lands in build/release/ and a copy goes to ~/.config/columbiafoundry/roku/: that copy plus
// the signing password is what rebuilds the key on any Roku later. See Docs/release.md.
import { rokuDeploy } from "roku-deploy";
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { askHidden } from "./ask.mjs";

const args = process.argv.slice(2);
const host = args.find((a) => !a.startsWith("--") && !a.endsWith(".pkg"));
const rekeyIdx = args.indexOf("--rekey");
const rekey = rekeyIdx >= 0 ? args[rekeyIdx + 1] : "";
if (!host || (rekeyIdx >= 0 && !rekey)) {
  console.error("usage: npm run package -- ROKU_IP [--rekey OLD.pkg]");
  process.exit(2);
}
const green = (s) => `\x1b[32m${s}\x1b[0m`;
const red = (s) => `\x1b[31m${s}\x1b[0m`;
const manifest = Object.fromEntries(
  readFileSync("roku/manifest", "utf8").split("\n").filter((l) => l.includes("=")).map((l) => l.split("=", 2)),
);
const version = `${manifest.major_version}.${manifest.minor_version}.${manifest.build_version}`;

process.stdout.write("building… ");
try {
  execFileSync("npx", ["bsc"], { stdio: "pipe" });
  console.log("ok");
} catch (e) {
  console.log(red("FAILED"));
  console.error(String(e.stdout || "") + String(e.stderr || ""));
  process.exit(1);
}

const password = process.env.ROKU_PASSWORD || (await askHidden("Roku dev password: "));
const signingPassword = process.env.ROKU_SIGNING_PASSWORD || (await askHidden("signing key password: "));
const opts = {
  host, password, signingPassword, rootDir: "build/staging", stagingDir: "build/deploy-staging",
  files: ["**/*"], outDir: "build/release", outFile: `drive-in-${version}`,
};

try {
  if (rekey) {
    process.stdout.write(`putting the signing key from ${rekey} on ${host}… `);
    await rokuDeploy.rekeyDevice({ ...opts, rekeySignedPackage: rekey });
    console.log("ok");
  }
  process.stdout.write(`installing and signing Drive-In ${version} on ${host}… `);
  const pkg = await rokuDeploy.deployAndSignPackage(opts);
  console.log("ok");
  const backupDir = join(homedir(), ".config", "columbiafoundry", "roku");
  mkdirSync(backupDir, { recursive: true });
  const backup = join(backupDir, `drive-in-${version}.pkg`);
  copyFileSync(pkg, backup);
  console.log(green(`\n✓ ${pkg}`));
  console.log(`  copy kept at ${backup} (with the signing password, it rebuilds the key: see Docs/release.md)`);
  console.log("  upload the .pkg in the Roku Developer Dashboard.");
} catch (e) {
  console.log(red("FAILED"));
  const m = e.message || String(e);
  if (/401|unauthori/i.test(m)) console.error("wrong dev password");
  else if (/key|sign|password/i.test(m)) console.error(`${m}\nno signing key on this box yet, or the wrong signing password? see Docs/release.md`);
  else console.error(m);
  process.exit(1);
}
