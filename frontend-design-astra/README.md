# Frontend Design Astra

[Русский](README.ru.md) · [Skill instructions](.claude/skills/frontend-design-astra/SKILL.md)

Use this skill to build interfaces where people need to understand data, compare options and complete a task. The agent plans what people should see first, composes the page around the actual content and tests the result at desktop and phone widths.

## When to choose Astra

Choose `frontend-design-astra` for a pricing page where visitors need to compare costs and terms before checkout. For a campaign announcing a new plan, consider Anthropic’s separate `frontend-design` skill. A calculation bug with no design changes usually needs neither skill.

This is the skill used for variant C in a three-way comparison of Marvel’s Spider-Man 2 landing pages. Invoke it explicitly to try the same approach on a campaign page. It works independently.

## Installation

Copy the entire [skill folder](.claude/skills/frontend-design-astra/) into your project at the path below and start a new session.

| Agent | Project-relative destination | Invocation |
| --- | --- | --- |
| Codex | `.agents/skills/frontend-design-astra/` | `$frontend-design-astra` |
| Claude Code | `.claude/skills/frontend-design-astra/` | `/frontend-design-astra` |

The skill requires no additional packages. For visual checks the agent needs a running page and a browser.

## Example

> $frontend-design-astra Redesign the plan selector. Show what changes when I switch from monthly to annual billing. Test both options on desktop and mobile up to the confirmation step.

Expect a working page that shows the total charge and billing period, preserves the selection through confirmation and comes with a short report on what the agent tested.
