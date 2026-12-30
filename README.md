<div align="center">

# 🤖 WebRobot — Claude Code plugin

### Tell Claude what your business needs to know. Get the data, the answers, the agents that keep watching, and the app to share it.

[![MCP](https://img.shields.io/badge/MCP-server-7c4fb5)](https://mcp-pro.webrobot.eu/mcp)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-5b54ec)](https://github.com/WebRobot-Ltd/claude-code-webrobot-skills)
[![Docs](https://img.shields.io/badge/docs-webrobot.eu-333)](https://docs.webrobot.eu)

</div>

<div align="center">
<img src="assets/demo.gif" width="880" alt="Claude Code with the WebRobot plugin finds open public tenders that fit a software house and scores them in a table">

<sub>A real session, cut and sped up: open public tenders scored against a company profile, from TED and ANAC open data.
<a href="https://media.webrobot.eu/sparklogs-web/media/usecase-public-tenders-claude-code.mp4">Watch the longer video</a>.</sub>
</div>

> You describe the goal, Claude does the work on [WebRobot](https://webrobot.eu): no data team to hire and no servers to run.

**What it is good for**

- **Know your market:** competitors' prices, new products, tenders, vacancies and trends, collected every day from public pages and open data.
- **Get answers from your own data:** upload a file, ask in plain words, get the table.
- **Let agents do the routine:** they work on a schedule or when something happens, and tell you what changed.
- **Turn it into a product:** publish an app for your team or your customers, with sign-in and payments.
- **Have a model of your own:** train an open model on your data and check that it really does better before you use it.

**What you can ask, as you would ask a colleague:**

| If you... | Say |
|---|---|
| sell products | *"Every morning compare my catalogue with these three shops and list where I am more expensive."* |
| look for clients or public contracts | *"Each Monday collect the new EU tenders on cloud and AI, compare them with what we offer and show me the best ten."* |
| buy from suppliers | *"Here are the price lists of this year and last year: which items went up more than 5%?"* |
| run sales or operations | *"Load this CSV and show the ten customers whose orders dropped most since last quarter."* |
| follow a sector | *"Collect the news and vacancies of these companies every day, and write me one page on Friday with what changed."* |
| want to launch a data product | *"Turn this dataset into an app with search, charts and a monthly subscription."* |
| answer many customers | *"Fine-tune a small open model on these support tickets and tell me if it beats the base model."* |

It runs on WebRobot's cloud in Europe or on your own cloud account, and Claude asks you before anything that costs money.
Under the hood: distributed Apache Spark, SQL, AI agents and open-weight models.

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

## Request access

You need a WebRobot account in an organization enabled for the complete version: it is included with a paid plan
and with the trial. Accounts open by invitation:
**[request yours with the code `GITHUB`](https://www.webrobot.eu/register?ref=GITHUB)**.

> **Trial: €1 for up to 3 months.** Write *"€1 trial"* in the request. It runs in your own cloud account, and your
> cloud and AI model costs stay with your providers. Nothing renews by itself. Places are limited and we choose the
> participants; the full conditions are on the [request page](https://www.webrobot.eu/register?ref=GITHUB).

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

Everything the key does is scoped to the key's organization and role. Plans and
prices: [www.webrobot.eu/pricing](https://www.webrobot.eu/pricing).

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

## Feedback

Something does not work, or you miss a use case? [Open an issue](https://github.com/WebRobot-Ltd/claude-code-webrobot-skills/issues).
If the plugin was useful to you, a star helps other people find it.

## License

MIT.

Maintained by [WebRobot Ltd](https://webrobot.eu) — support@webrobot.eu.
