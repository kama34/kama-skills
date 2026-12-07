#!/usr/bin/env python3
"""Install Project LLM Wiki in the current user's home on Windows or Linux."""
import argparse
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


OPENWIKI_VERSION = "0.9.0"
MIN_NODE = (22, 22, 0)
HOSTS = {
    "codex": ("codex", "login"),
    "claude": ("claude", "auth", "login", "--claudeai"),
    "cursor": ("cursor-agent", "login"),
    "grok": ("grok", "login", "--oauth"),
}


def resolve_command(name):
    command = shutil.which(name)
    if not command:
        raise RuntimeError(f"Install {name} and add it to PATH first.")
    return command


def check_node_version(node):
    output = subprocess.check_output([node, "--version"], text=True).strip()
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", output)
    if not match or tuple(map(int, match.groups())) < MIN_NODE:
        raise RuntimeError(f"Node.js 22.22.0 or newer is required (found {output!r}).")


def write_launcher(bin_dir, command, suffix):
    if os.name == "nt":
        path = bin_dir / f"{command}.cmd"
        contents = (
            "@echo off\nsetlocal DisableDelayedExpansion\n"
            f'node "%USERPROFILE%/.local/share/openwiki-mac/toolkit/{suffix}" %*\n'
        )
    else:
        path = bin_dir / command
        contents = (
            "#!/bin/sh\n"
            'exec node "$HOME/.local/share/openwiki-mac/toolkit/'
            + suffix
            + '" "$@"\n'
        )
    path.write_text(contents, encoding="utf-8")
    if os.name != "nt":
        path.chmod(stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)


def install(hosts, login):
    source = Path(__file__).resolve().parent
    node = resolve_command("node")
    npm = resolve_command("npm.cmd" if os.name == "nt" else "npm")
    resolve_command("git")
    check_node_version(node)
    if "grok" in hosts:
        resolve_command("grok")
    if login:
        login_commands = [[resolve_command(HOSTS[host][0]), *HOSTS[host][1:]] for host in hosts]
    home = Path.home()
    local = home / ".local"
    app = local / "share/openwiki-runtime/app"
    toolkit = local / "share/openwiki-mac/toolkit"
    bin_dir = local / "bin"
    for directory in (app, toolkit, bin_dir):
        directory.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "OPENWIKI_TELEMETRY_DISABLED": "1"}
    subprocess.run(
        [npm, "install", "--prefix", ".", f"openwiki@{OPENWIKI_VERSION}", "--no-audit", "--no-fund"],
        cwd=app,
        env=env,
        check=True,
    )
    for name in (
        "openwiki-portable.mjs",
        "openwiki-login.mjs",
        "openwiki-portable-update.yml",
    ):
        shutil.copyfile(source / name, toolkit / name)
    shutil.copyfile(source.parent / "SKILL.md", toolkit / "SKILL.md")
    for name in ("openwiki-mac-job", "openwiki-mac-publish", "openwiki-local-register.py"):
        shutil.copyfile(source / name, bin_dir / name)
    write_launcher(bin_dir, "openwiki", "openwiki-portable.mjs")
    write_launcher(bin_dir, "openwiki-local-login", "openwiki-login.mjs")
    for host in hosts:
        subprocess.run(
            [node, str(toolkit / "openwiki-portable.mjs"), "host", host],
            env=env,
            check=True,
        )
    if login:
        for command in login_commands:
            subprocess.run(command, env=env, check=True)
    print(f"Installed OpenWiki {OPENWIKI_VERSION}. Add {bin_dir} to PATH for the optional commands.")
    if hosts:
        print("Restart the selected agents to load Project LLM Wiki.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hosts", nargs="*", metavar="HOST",
                        help="codex, claude, cursor, or grok (default: codex)")
    parser.add_argument("--no-host", action="store_true", help="install the runtime without setting up an agent")
    parser.add_argument("--login", action="store_true", help="open each selected agent's official sign-in")
    args = parser.parse_args()
    if args.no_host and (args.hosts or args.login):
        parser.error("--no-host cannot be combined with a host or --login")
    if any(host not in HOSTS for host in args.hosts):
        parser.error("HOST must be codex, claude, cursor, or grok")
    hosts = [] if args.no_host else list(dict.fromkeys(args.hosts)) or ["codex"]
    try:
        install(hosts, args.login)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Installation failed: {error}\n")


if __name__ == "__main__":
    main()
