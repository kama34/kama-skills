#!/usr/bin/env node
import { spawn } from "node:child_process";
import { homedir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const wiki = join(homedir(), ".local", "share", "openwiki-runtime", "app", "node_modules", "openwiki");
const load = (relativePath) => import(pathToFileURL(join(wiki, relativePath)).href);
const { loginWithChatGPT, codexTokensToEnv } = await load("dist/agent/openai-chatgpt-oauth.js");
const { saveOpenWikiEnv } = await load("dist/config/env.js");

process.umask(0o077);
const tokens = await loginWithChatGPT((url) => {
  const [command, ...args] = process.platform === "win32"
    ? ["rundll32.exe", "url.dll,FileProtocolHandler", url]
    : [process.platform === "darwin" ? "open" : "xdg-open", url];
  console.log("Confirm ChatGPT sign-in in your browser. Open this URL on the runner if needed:");
  console.log(url);
  const browser = spawn(command, args, { stdio: "ignore" });
  browser.on("error", () => {});
  browser.unref();
});
await saveOpenWikiEnv({
  ...codexTokensToEnv(tokens),
  OPENWIKI_PROVIDER: "openai-chatgpt",
  OPENWIKI_TELEMETRY_DISABLED: "1",
});
console.log("OpenWiki saved the ChatGPT sign-in locally.");
