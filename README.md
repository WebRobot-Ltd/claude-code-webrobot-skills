<div align="center">

# 🤖 WebRobot — Claude Code plugin

### Turn Claude Code into a data engineer — build data pipelines, query the datasets, run agents on them, all by conversation.

[![MCP](https://img.shields.io/badge/MCP-server-7c4fb5)](https://mcp-pro.webrobot.eu/mcp)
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
- The hosted **WebRobot MCP server** `https://mcp-pro.webrobot.eu/mcp`, which exposes
  the WebRobot API as typed tools Claude calls directly.

The plugin lives in [`plugins/webrobot/`](plugins/webrobot/) (`.claude-plugin/plugin.json`
+ `skills/` + README).

---

## Install

```
/plugin marketplace add https://github.com/WebRobot-Ltd/claude-code-webrobot-skills.git#full
/plugin install webrobot@webrobot
```

The `#full` at the end picks this complete version (browser and rotating exits, for enabled
organizations); without it you get the standard one. If you already added the standard
marketplace, remove it first: `/plugin marketplace remove webrobot`.

Claude Code connects the `webrobot` MCP server declared in `plugin.json`. Nothing to
install locally.

## Configure credentials

Leave the plugin's **WebRobot API key** option empty and sign in with your WebRobot account:
`/mcp` → `webrobot` opens the WebRobot sign-in page. To use an **API key** instead, enter it in
that option (stored as a secret, sent as the `X-API-Key` header); change it later from
`/plugin` → `webrobot`.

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

## Install in OpenClaw

The same plugin installs in [OpenClaw](https://openclaw.ai) as a Claude bundle: the skills load as
OpenClaw skills. From ClawHub:

```
openclaw plugins install @webrobot/webrobot
```

or straight from this repository:

```
openclaw plugins install webrobot --marketplace WebRobot-Ltd/claude-code-webrobot-skills
```

OpenClaw does not ask for the key, so connect the MCP server yourself, with the key in an
environment variable of the Gateway (never in the config file):

```
export WEBROBOT_API_KEY=<key_id>:<secret>
openclaw mcp set webrobot '{"url":"https://mcp-pro.webrobot.eu/mcp","transport":"streamable-http","headers":{"X-API-Key":"${WEBROBOT_API_KEY}"},"connectionTimeoutMs":30000}'
openclaw mcp probe webrobot
```

`probe` should list the WebRobot tools. The skills and the tools work with any model OpenClaw
runs, including open-weight models served behind an OpenAI-compatible endpoint.

## Use the MCP server from any MCP client

The hosted server is listed in the **official MCP Registry** as
[`eu.webrobot/webrobot`](https://registry.modelcontextprotocol.io/v0.1/servers?search=eu.webrobot/webrobot).
It is a remote **streamable HTTP** server; every call needs your WebRobot API key in the
`X-API-Key` header.

| | |
| --- | --- |
| URL | `https://mcp-pro.webrobot.eu/mcp` |
| Transport | streamable HTTP |
| Auth header | `X-API-Key: <key_id>:<secret>` |
| Get a key | [www.webrobot.eu/dashboard/api](https://www.webrobot.eu/dashboard/api) → **Request New API Key** (access is by invitation during launch: [request it here](https://www.webrobot.eu/register)) |

**What you can ask once it is connected** — in plain words, the agent picks the tools:

- *"Collect every product and price from these three shops each morning and tell me who undercuts me."*
- *"Load this CSV, then show the ten customers whose orders dropped most since last quarter."*
- *"Build an agent that reads our contracts and answers with the page it found the answer on."*
- *"Run the pipeline I saved yesterday and show me the first 20 rows."*

**Claude Code** (without the plugin):

```bash
claude mcp add --transport http webrobot https://mcp-pro.webrobot.eu/mcp \
  --header "X-API-Key: <key_id>:<secret>"
```

**Cursor** (`~/.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "webrobot": {
      "url": "https://mcp-pro.webrobot.eu/mcp",
      "headers": { "X-API-Key": "<key_id>:<secret>" }
    }
  }
}
```

**VS Code** (`.vscode/mcp.json`, the key is asked once and stored as a secret):

```json
{
  "inputs": [
    { "type": "promptString", "id": "webrobot-key", "description": "WebRobot API key (key_id:secret)", "password": true }
  ],
  "servers": {
    "webrobot": {
      "type": "http",
      "url": "https://mcp-pro.webrobot.eu/mcp",
      "headers": { "X-API-Key": "${input:webrobot-key}" }
    }
  }
}
```

**Clients that only speak stdio** (e.g. older desktop apps) can bridge with `mcp-remote`:

```json
{
  "mcpServers": {
    "webrobot": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://mcp-pro.webrobot.eu/mcp", "--header", "X-API-Key:${WEBROBOT_API_KEY}"],
      "env": { "WEBROBOT_API_KEY": "<key_id>:<secret>" }
    }
  }
}
```

Everything the key does is scoped to the key's organization and role. Pricing starts at
€9/month — see [www.webrobot.eu/pricing](https://www.webrobot.eu/pricing).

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
- Pipelines collect public pages only (no logins, no paywalls; social platforms through
  their official APIs). Pages that need JavaScript, a regional exit or a steady session are
  read with a real browser and rotating exits; captchas are handed to a person.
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
