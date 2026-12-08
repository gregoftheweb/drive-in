// A password typed without echo (or read from stdin when piped). Never stored.
import { readFileSync } from "node:fs";

export async function askHidden(prompt) {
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
