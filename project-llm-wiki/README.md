# Project LLM Wiki

[Русский](README.ru.md)

Ask your coding agent to **“Create an LLM Wiki in this project.”** The skill turns repository code and documents into a structured Markdown knowledge base with topic pages, navigation, and links to original evidence.

For an eligible GitHub repository, the same request sets up automatic maintenance. A PR merge into `main` queues a job on your Mac. OpenWiki refreshes affected pages and opens a verified Wiki PR. Repository rules govern whether it can merge automatically. A repeat on the same sources skips generation. The queue and scheduled checks catch up after the Mac returns online.

## Install on Mac

The bundled installer supports Apple Silicon macOS with Git, Python 3, GitHub CLI and your chosen coding agent. Background setup expects a trusted private repository in your personal GitHub account with `main` as its default branch.

```sh
git clone https://github.com/kama34/kama-skills.git
cd kama-skills/project-llm-wiki/.claude/skills/project-llm-wiki/scripts
./install-mac codex
```

The installer also accepts `claude`, `cursor` and `grok`. Ensure `~/.local/bin` is on the PATH inherited by the agent, then restart it and open the project. If the folder has no Git repository, the skill offers to initialize Git and waits for your choice. A local Git repository can have a local Wiki before it has a GitHub remote. Say “Create an LLM Wiki locally only” to choose local mode explicitly.

## Model sign-in

For interactive authoring, OpenWiki uses the current session in Codex, Claude Code, Cursor, or Grok Build. If you need to sign in, run `openwiki-host-setup <agent> --login`. For background generation, run `openwiki-mac-login` once to connect your ChatGPT subscription. Anthropic and xAI API keys are explicit alternatives for the background job. For Anthropic, store `ANTHROPIC_API_KEY` in the local OpenWiki environment using its setup wizard. For xAI, put only the key in `~/.openwiki/xai-api-key` and set permissions to `600`. Then run `openwiki-mac-enroll --provider anthropic --model <id>` or `openwiki-mac-enroll --provider xai --model <id>` in the project using a model available to your API account.

Source scope is controlled by project rules and `.openwikiignore`. The chosen model receives the permitted source material. GitHub receives the generated Markdown and source references. OpenWiki telemetry is disabled by the installer. Credentials are stored outside Git. Only connect a Mac runner to a repository whose workflow authors you trust.
