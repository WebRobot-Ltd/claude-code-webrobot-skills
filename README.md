<div align="center">

# 🤖 WebRobot — Claude Code plugin

### Turn Claude Code into a data engineer — build data pipelines, query the datasets, run agents on them, all by conversation.

[![MCP](https://img.shields.io/badge/MCP-server-7c4fb5)](https://mcp-data.webrobot.eu/mcp)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-5b54ec)](https://github.com/WebRobot-Ltd/claude-code-webrobot-skills)
[![Docs](https://img.shields.io/badge/docs-webrobot.eu-333)](https://docs.webrobot.eu)

</div>

> **WebRobot is "ETL for AI Agents"** — a **Spark-native**, **EU-sovereign (BYOC)** data platform that AI agents
> operate end to end: *from a URL to an insight in a conversation.* This plugin is the
> front door from Claude Code.

It bundles:

- **9 skills** covering setup, pipelines, datasets and SQL, agents (profiles, runs,
  schedules, triggers), fine-tuning and serving open-weight models, vertical apps,
  app hosting (preview), inline Python transforms and BYOC run settings.
- The hosted **WebRobot MCP server** `https://mcp-data.webrobot.eu/mcp`, which exposes
  the WebRobot API as typed tools Claude calls directly.

The plugin lives in [`plugins/webrobot/`](plugins/webrobot/) (`.claude-plugin/plugin.json`
+ `skills/` + README).

---

## Install

```
/plugin marketplace add WebRobot-Ltd/claude-code-webrobot-skills
/plugin install webrobot@webrobot
```

Claude Code connects the `webrobot` MCP server declared in `plugin.json`. Nothing to
install locally.

## Configure credentials

The MCP server authenticates every call with your **WebRobot API key**, sent as the
`X-API-Key` header. Claude Code asks for it when the plugin is enabled (the plugin's
**WebRobot API key** option, stored as a secret); change it later from `/plugin` →
`webrobot`.

Create the key in the console under **Developer → API → Request New API Key**; the value
is the key id and the secret joined by a colon. Everything the key does is scoped to the
key's organization and role. Check the connection with `/mcp`, then ask Claude "who am I
on WebRobot?" (the `webrobot-setup` skill).

**What you can ask once it is connected:**

- *"Collect every product and price from these three shops each morning and tell me who undercuts me."*
- *"Load this CSV, then show the ten customers whose orders dropped most since last quarter."*
- *"Fine-tune a small open model on these support tickets and tell me if it beats the base model."*
- *"Run the pipeline I saved yesterday and show me the first 20 rows."*

---

## Skills

| Slash command | What it covers |
| --- | --- |
| `/webrobot-setup` | Connect, verify the key, task → tool map. Start here. |
| `/webrobot-overview` | What the platform does and how its parts fit together. |
| `/webrobot-pipeline` | Build, validate, apply and run pipeline manifests: stage catalog, positional `args`, pagination, extraction, multi-source match. |
| `/webrobot-datasets` | Upload data, SQL over datasets and run outputs. |
| `/webrobot-agents` | Agent profiles, runs with a budget, schedules, triggers after a job. |
| `/webrobot-fine-tuning` | `kind: FineTuning` manifests, cost ceiling, evaluation, serving the adapter. |
| `/webrobot-app-builder` | Vertical apps: manifest, draft, publish. |
| `/webrobot-app-hosting` | Host your own containers on a cluster in your cloud account (preview). |
| `/webrobot-python-extension` | Inline Python transforms in a pipeline. |

## Safety by design

- Agents may connect only to WebRobot's own MCP servers; a spec that lists any other
  server, a local server, or turns permission prompts off is refused by the server.
- Vertical apps published from the plugin cannot call external APIs.
- Pipelines fetch public pages over plain HTTP only (no browser automation, no logins,
  no paywalls; social platforms through their official APIs).
- Anything that spends money (runs, fine-tuning, model serving, publishing) is confirmed
  with you first.

---

## Repository layout

```
.claude-plugin/marketplace.json  Marketplace manifest (lists plugins/webrobot)
plugins/webrobot/                The plugin
  .claude-plugin/plugin.json     Plugin manifest (userConfig api_key + MCP server)
  README.md
  skills/<name>/SKILL.md         The 9 skills
```

## License

MIT.

Maintained by [WebRobot Ltd](https://webrobot.eu) — support@webrobot.eu.
