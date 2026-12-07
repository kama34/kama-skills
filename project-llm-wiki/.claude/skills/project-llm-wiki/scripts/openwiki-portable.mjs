#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { copyFile, mkdir } from "node:fs/promises";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const home = homedir();
const launcher = fileURLToPath(import.meta.url);
const wiki = join(home, ".local", "share", "openwiki-runtime", "app", "node_modules", "openwiki");
const load = (relativePath) => import(pathToFileURL(join(wiki, relativePath)).href);

process.env.OPENWIKI_TELEMETRY_DISABLED = "1";
const [command, host, ...rest] = process.argv.slice(2);
if (command !== "host") {
  await load("dist/cli/cli.js");
} else if (rest.length || !["codex", "claude", "cursor", "grok"].includes(host)) {
  console.error("Usage: node openwiki-portable.mjs host codex|claude|cursor|grok");
  process.exitCode = 2;
} else {
  let skillDirectory;
  if (host === "grok") {
    const result = spawnSync("grok", [
      "mcp", "add", "--scope", "user", "openwiki", "--", process.execPath, launcher, "mcp",
    ], { stdio: "inherit" });
    if (result.error || result.status !== 0) {
      throw new Error("Grok could not register OpenWiki. Check that the Grok Build CLI is available in PATH.");
    }
    skillDirectory = join(home, ".grok", "skills", "openwiki");
    await mkdir(skillDirectory, { recursive: true });
    await copyFile(join(wiki, "integrations", "openwiki", "SKILL.md"), join(skillDirectory, "SKILL.md"));
  } else {
    const { installHostIntegration } = await load("dist/integrations/install/installer.js");
    const { getHostTarget } = await load("dist/integrations/install/registry.js");
    const installed = await installHostIntegration(getHostTarget(host), {
      scope: "user",
      root: home,
      mcpServerCommand: { command: process.execPath, args: [launcher, "mcp", "--host", host] },
    });
    skillDirectory = installed.skillDirectory;
  }
  const projectSkill = join(dirname(skillDirectory), "project-llm-wiki");
  await mkdir(projectSkill, { recursive: true });
  await copyFile(join(dirname(launcher), "SKILL.md"), join(projectSkill, "SKILL.md"));
  console.log(`OpenWiki and Project LLM Wiki are ready for ${host}.`);
}
