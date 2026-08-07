import { cpSync, existsSync } from "node:fs";
import { spawn } from "node:child_process";

const standaloneRoot = ".next/standalone";
if (!existsSync(`${standaloneRoot}/server.js`)) {
  throw new Error("Build the Next.js application before running Playwright.");
}

cpSync(".next/static", `${standaloneRoot}/.next/static`, { recursive: true, force: true });
if (existsSync("public")) {
  cpSync("public", `${standaloneRoot}/public`, { recursive: true, force: true });
}

const server = spawn(process.execPath, [`${standaloneRoot}/server.js`], {
  stdio: "inherit",
  env: {
    ...process.env,
    HOSTNAME: "127.0.0.1",
    PORT: "3010",
  },
});

server.on("exit", (code) => process.exit(code ?? 0));
