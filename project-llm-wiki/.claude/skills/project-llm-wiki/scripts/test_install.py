"""Smoke-test the installed runtime and local MCP registration without login."""

import json
from pathlib import Path
import subprocess


def main():
    home = Path.home()
    toolkit = home / ".local/share/openwiki-mac/toolkit"
    runtime = home / ".local/share/openwiki-runtime/app/node_modules/openwiki"
    launcher = toolkit / "openwiki-portable.mjs"
    manifest = json.loads((runtime / "package.json").read_text(encoding="utf-8"))
    assert manifest["version"] == "0.9.0"
    for name in ("openwiki-mac-job", "openwiki-mac-publish", "openwiki-local-register.py"):
        assert (home / ".local/bin" / name).is_file()
    assert (toolkit / "openwiki-portable-update.yml").is_file()
    subprocess.run(["node", str(launcher), "host", "codex"], check=True, timeout=30)
    assert (home / ".agents/skills/project-llm-wiki/SKILL.md").is_file()
    config = (home / ".codex/config.toml").read_text(encoding="utf-8")
    assert str(launcher).replace("\\", "\\\\") in config or launcher.as_posix() in config
    request = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params":{
        "protocolVersion":"2024-11-05", "capabilities":{}, "clientInfo":{"name":"wiki-smoke","version":"1"}
    }}
    result = subprocess.run(
        ["node", str(launcher), "mcp", "--host", "codex"],
        input=json.dumps(request) + "\n", text=True, capture_output=True, timeout=30, check=True,
    )
    response = next(json.loads(line) for line in result.stdout.splitlines() if line.startswith("{"))
    assert response["id"] == 1 and response["result"]["serverInfo"]["name"]
    print("Installed OpenWiki answered a native MCP handshake.")


if __name__ == "__main__":
    main()
