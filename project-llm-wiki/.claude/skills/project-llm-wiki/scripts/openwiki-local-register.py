#!/usr/bin/env python3
"""Bind a GitHub runner already configured on this Windows/Linux machine."""

import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile

LABEL = "openwiki-local"
PROJECTS = Path.home() / ".local/share/openwiki-mac/projects"


def output(*args):
    return subprocess.check_output(args, encoding="utf-8").strip()


def github(endpoint):
    return json.loads(output("gh", "api", "--hostname", "github.com", endpoint))


def fail(message):
    raise ValueError(message)


def project():
    root = Path(output("git", "rev-parse", "--show-toplevel")).resolve()
    common = Path(output("git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
    checkout = common.parent if common.name == ".git" else root
    url = output("git", "-C", str(checkout), "remote", "get-url", "origin")
    origin = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([\w.-]+)/([\w.-]+?)(?:\.git)?/?",
                          url, re.ASCII | re.I)
    if not origin or any(item in {".", ".."} for item in origin.groups()):
        fail("Use a github.com origin without embedded credentials.")
    slug = "/".join(origin.groups())
    remote = github(f"repos/{slug}")
    account = github("user")["login"]
    owner = remote["owner"]
    if (owner["type"] != "User" or owner["login"].casefold() != account.casefold()
            or not remote["private"] or remote["archived"] or not remote["permissions"].get("admin")):
        fail("Use your trusted, private personal GitHub repository with admin access.")
    if remote["default_branch"] != "main" or remote["full_name"].casefold() != slug.casefold():
        fail("Expected the current origin and default branch main.")
    return {"repository": remote["full_name"], "checkout": str(checkout), "branch": "main"}


def runner_id(directory, slug):
    config = json.loads((directory / ".runner").read_text(encoding="utf-8-sig"))
    config = {k.casefold(): v for k, v in config.items()}
    if str(config.get("githuburl")).rstrip("/").casefold() != f"https://github.com/{slug}".casefold():
        fail("The runner was registered to a different repository.")
    agent_id = config.get("agentid")
    if not isinstance(agent_id, int) or agent_id < 1:
        fail("Invalid runner ID.")
    runner = github(f"repos/{slug}/actions/runners/{agent_id}")
    labels = {item["name"].casefold() for item in runner["labels"]}
    if runner["name"] != config.get("agentname") or LABEL not in labels or runner["os"].casefold() != platform.system().casefold():
        fail(f"Runner identity, OS or required label {LABEL} does not match GitHub.")
    return agent_id, runner["status"]


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
        out.write("\n")
    temporary = Path(out.name)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check the repository without changing its configuration")
    parser.add_argument("--runner-dir", type=Path, help="directory with the runner's local .runner file")
    parser.add_argument("--provider", choices=("chatgpt", "anthropic", "xai"))
    parser.add_argument("--model")
    args = parser.parse_args()
    if platform.system() not in {"Windows", "Linux"}:
        parser.error("Use openwiki-mac-enroll on macOS.")
    if not args.check and not args.runner_dir:
        parser.error("--runner-dir is required when connecting the runner.")
    if args.model and not args.provider or args.provider in {"anthropic", "xai"} and not args.model:
        parser.error("Pass --provider with --model when choosing Anthropic or xAI.")
    os.umask(0o077)
    data = project()
    slug = data["repository"]
    path = PROJECTS / slug / "project.json"
    previous = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    if previous and any(previous.get(k) != v for k, v in data.items()):
        fail("This project is already bound to another checkout on this machine.")
    if args.check and not args.runner_dir:
        print(f"{slug} is eligible. Runner label: {LABEL}.")
        return
    agent_id, status = runner_id(args.runner_dir.resolve(), slug)
    if previous.get("runnerId", agent_id) != agent_id:
        fail("This project is already bound to a different runner on this machine.")
    if status != "online":
        fail("Start the runner as the operating-system user who installed OpenWiki, then retry.")
    if not args.check:
        updated = {**previous, **data, "runnerId": agent_id}
        if args.provider:
            updated["modelProvider"] = args.provider
            if args.model:
                updated["model"] = args.model
            else:
                updated.pop("model", None)
        save(path, updated)
    print(f"{slug}: runner {agent_id} is online and has the {LABEL} label.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        if isinstance(error, subprocess.CalledProcessError):
            sys.exit("Git or GitHub CLI failed. Check the current repository and gh auth status.")
        sys.exit(f"OpenWiki: {error}")
