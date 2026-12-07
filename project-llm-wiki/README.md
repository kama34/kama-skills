# Project LLM Wiki

[Русский](README.ru.md)

Ask your coding agent to **“Create an LLM Wiki in this project.”** The skill turns repository code and documents into a structured Markdown knowledge base with topic pages, navigation, and links to original evidence.

For an eligible GitHub repository, the same request sets up automatic maintenance. A PR merge into `main` queues a job on your computer. OpenWiki refreshes affected pages and opens a verified Wiki PR. When repository rules permit automatic merges, the standard `openwiki-mac-publish` step merges the verified Wiki PR. To switch an existing review-only workflow, replace its PR-only publisher in the workflow. `OPENWIKI_USE_LOCAL_GH=true` selects the local GitHub CLI credentials. Verify the resulting PR is merged and that `main` contains the refreshed pages and the source snapshot. A repeat on the same sources skips generation. The queue and scheduled checks catch up after the runner returns online.

## Install

Install Git, Python 3.10 or later, and your coding agent. Background updates also need a signed-in GitHub CLI and a trusted private repository in your personal GitHub account with `main` as its default branch.

```sh
git clone https://github.com/kama34/kama-skills.git
cd kama-skills/project-llm-wiki/.claude/skills/project-llm-wiki/scripts
```

| OS | Command | Additional prerequisites |
|---|---|---|
| macOS, Apple Silicon | `./install-mac codex` | Bundles a pinned version of Node.js |
| Windows, PowerShell | `python install.py codex` | Node.js 22.22+, npm and Git for Windows |
| Linux | `python3 install.py codex` | Node.js 22.22+ and npm |

The installer also accepts `claude`, `cursor` and `grok`. On macOS and Linux, ensure `~/.local/bin` is on the PATH inherited by the agent. On Windows, add `%USERPROFILE%\.local\bin` to your user PATH and reopen the terminal if you want to call its commands by name. Restart your agent and open the project. If the folder has no Git repository, the skill offers to initialize Git and waits for your choice. A local Git repository can have a local Wiki before it has a GitHub remote. Say “Create an LLM Wiki locally only” to choose local mode explicitly.

## Background updates on Windows and Linux

1. Open **Settings → Actions → Runners → New self-hosted runner** in your private repository. Follow the platform instructions and add the `openwiki-local` label when you configure the runner. [GitHub runner setup](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/add-runners)
2. Run `run.cmd` on Windows or `./run.sh` on Linux under the same OS user who installed OpenWiki and signed in to ChatGPT and GitHub CLI. A persistent service must use that account and have Git, Bash, Node.js, Python and GitHub CLI on PATH. [GitHub runner service](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/configure-the-application)
3. In the project folder run `python "$HOME/.local/bin/openwiki-local-register.py" --runner-dir "C:/actions-runner"` in PowerShell, or `python3 "$HOME/.local/bin/openwiki-local-register.py" --runner-dir "$HOME/actions-runner"` on Linux. Use the actual directory containing the runner's `.runner` file.
4. Ask the agent to connect automatic updates. It adds the portable workflow and verifies publishing permissions. It starts when the workflow reaches `main`. When moving from a Mac runner, replace the prior workflow in the same file.

## Model sign-in

For interactive authoring, OpenWiki uses the current session in Codex, Claude Code, Cursor, or Grok Build. If you need to sign in, run `openwiki-host-setup <agent> --login` on macOS, or use `install.py <agent> --login` or the agent's built-in sign-in on Windows and Linux. For background generation, connect your ChatGPT subscription once per OS account with `openwiki-mac-login` on macOS or `node "$HOME/.local/share/openwiki-mac/toolkit/openwiki-login.mjs"` on Windows and Linux. Anthropic and xAI API keys are explicit alternatives for the background job. For Anthropic, store `ANTHROPIC_API_KEY` in the local OpenWiki environment using its setup wizard. For xAI, put only the key in `~/.openwiki/xai-api-key` and restrict access to your account. On Unix set permissions to `600`. On Windows use the file's ACL and allow your account, SYSTEM and local Administrators. On macOS run `openwiki-mac-enroll --provider anthropic --model <id>` or `openwiki-mac-enroll --provider xai --model <id>` in the project using a model available to your API account. On Windows and Linux pass the same `--provider` and `--model` options to the local registration command above.

Source scope is controlled by project rules and `.openwikiignore`. The chosen model receives the permitted source material. GitHub receives the generated Markdown and source references. OpenWiki telemetry is disabled by the installer. Credentials are stored outside Git. Only connect a local runner to a repository whose workflow authors you trust.
