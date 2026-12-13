<div align="center">

# 🤖 WebRobot — Claude Code plugin &amp; MCP server

### Turn Claude Code into a data engineer — scrape the web, build Spark ETL pipelines, and run them, all by conversation.

[![MCP](https://img.shields.io/badge/MCP-server-7c4fb5)](https://mcp-full.webrobot.eu/mcp)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-5b54ec)](https://github.com/WebRobot-Ltd/claude-code-webrobot-skills)
[![Live demo](https://img.shields.io/badge/%E2%96%B6-live%20demo-00bcd4)](https://portal.webrobot.eu/chat.html)
[![Docs](https://img.shields.io/badge/docs-webrobot.eu-333)](https://docs.webrobot.eu)

<!-- DEMO GIF — drop docs/media/demo.gif here once recorded. Shot list: docs/media/README.md -->
<!-- ![WebRobot in Claude Code](docs/media/demo.gif) -->
**🎬 Demo GIF coming soon** — meanwhile try the **[▶ live demo](https://portal.webrobot.eu/chat.html)**.

</div>

> **WebRobot is "ETL for AI Agents"** — a **Spark-native**, **EU-sovereign (BYOC)**
> data platform that AI agents operate end to end: *from a URL to an insight in a
> conversation.* This plugin is the front door from Claude Code.

It bundles:

- **14 skills** — invokable as slash commands inside Claude Code — covering setup,
  datasets and SQL, pipelines, Agent Studio agents and teams, background runs and
  schedules, vertical apps, admin, the CLI, the public SDKs and plugin development.
- A hosted **Model Context Protocol (MCP) server** that exposes the WebRobot
  REST API as typed tools Claude can call directly (list / create / execute /
  inspect datasets, pipelines, jobs, agents and teams, schedules, knowledge, analytics
  reports and admin entities).

Repo: [github.com/WebRobot-Ltd/claude-code-webrobot-skills](https://github.com/WebRobot-Ltd/claude-code-webrobot-skills)
— ships as `plugins/webrobot/` (`.claude-plugin/plugin.json` + `skills/`), plus the optional `mcp-server/`.

> ⭐ **If this is useful, star the repo** — it helps other data &amp; AI engineers find it.

---

## Install

In Claude Code, add this repository as a plugin source and install the
`webrobot` plugin:

```
/plugin marketplace add WebRobot-Ltd/claude-code-webrobot-skills
/plugin install webrobot@webrobot
```

From a terminal the same is `claude plugin marketplace add WebRobot-Ltd/claude-code-webrobot-skills`
then `claude plugin install webrobot@webrobot`.

Claude Code picks up the skills and connects the `webrobot` MCP server from
`plugin.json`: the **hosted, authenticated** endpoint
`https://mcp-full.webrobot.eu/mcp`. Nothing to install locally.

## Configure credentials

The MCP server authenticates every call with your **WebRobot API key**, sent as the `X-API-Key`
header. Claude Code asks for it when the plugin is enabled (the plugin's **WebRobot API key**
option, stored as a secret); change it later from `/plugin` → `webrobot`. From a terminal:
`claude plugin install webrobot@webrobot --config api_key=<key_id>:<secret>`.

Create the key in the console under **Developer → API → Request New API Key**; the value is the
key id and the secret joined by a colon. Everything the key does is scoped to the key's
organization and role. Check the connection with `/mcp`, then ask Claude to run `getCurrentUser`
(start with the `webrobot-setup` skill).

The plugin itself lives in [`plugins/webrobot/`](plugins/webrobot/) (manifest, skills, README);
the rest of this repository is supporting material.

> The bundled `mcp-server/` (a local Python MCP that wraps the REST API) is kept
> for offline/self-hosted use. To run it instead, set `mcpServers.webrobot` to
> `{ "command": "python3", "args": ["${CLAUDE_PLUGIN_ROOT}/mcp-server/server.py"] }`,
> `pip install -r mcp-server/requirements.txt`, and set `WEBROBOT_API_ENDPOINT`
> (`https://api.webrobot.eu`) and `WEBROBOT_API_KEY`.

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
openclaw mcp set webrobot '{"url":"https://mcp-full.webrobot.eu/mcp","transport":"streamable-http","headers":{"X-API-Key":"${WEBROBOT_API_KEY}"},"connectionTimeoutMs":30000}'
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
| URL | `https://mcp-full.webrobot.eu/mcp` |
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
claude mcp add --transport http webrobot https://mcp-full.webrobot.eu/mcp \
  --header "X-API-Key: <key_id>:<secret>"
```

**Cursor** (`~/.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "webrobot": {
      "url": "https://mcp-full.webrobot.eu/mcp",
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
      "url": "https://mcp-full.webrobot.eu/mcp",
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
      "args": ["-y", "mcp-remote", "https://mcp-full.webrobot.eu/mcp", "--header", "X-API-Key:${WEBROBOT_API_KEY}"],
      "env": { "WEBROBOT_API_KEY": "<key_id>:<secret>" }
    }
  }
}
```

Everything the key does is scoped to the key's organization and role. Pricing starts at
€9/month — see [www.webrobot.eu/pricing](https://www.webrobot.eu/pricing).

---

## Skills

| Slash command | What it covers |
| --- | --- |
| `/webrobot-overview` | Platform overview: vision, architecture, pricing tiers, BYOC model, GTM phases, roadmap, competitive positioning. The "what is this" entry point. |
| `/webrobot-pipeline` | Build, validate, deploy pipeline manifests. Stage catalog, positional `args`, the LLM-driven e-commerce flow (`auto_internal_search` → `intelligentExplore` / `intelligentJoin` → `iextract`), and the agentic `browser_use` stage. |
| `/webrobot-cli` | Use the `webrobot` CLI to manage projects, jobs, agents, datasets, plugins, pipeline execution. |
| `/webrobot-admin` | Direct admin operations against the WebRobot API: projects, jobs, executions, agents, datasets, cloud credentials, LLM providers. |
| `/webrobot-plugin-dev` | Build WebRobot plugins — custom ETL stages (Scala SDK) and REST API endpoints (Java JAX-RS). |
| `/webrobot-python-extension` | Write, register, and embed Python Extension functions for pipelines without writing Scala. |
| `/webrobot-frontend-plugin-dev` | Build a partner-authored UI plugin for the WebRobot dashboard (Next.js). Plugins ship as a ZIP of ESM bundles, upload to MinIO, hot-load at runtime. |
| `/webrobot-sdk-java` | Consume the WebRobot REST API from JVM apps using the public `webrobot-sdk` JAR. |
| `/webrobot-sdk-nodejs` | Consume the WebRobot REST API from Node.js / TypeScript using the public npm package. |
| `/webrobot-sdk-python` | Consume the WebRobot REST API from Python using the public package. |

Each skill is a self-contained markdown file under `plugins/webrobot/skills/<name>/SKILL.md`
plus optional companion files (examples, scripts) in the same directory.

---

## MCP server tools

The hosted server (`https://mcp-full.webrobot.eu/mcp`) exposes the WebRobot REST API
as **~500 typed tools**, one per API operation (tool name = the OpenAPI operationId).
The ones you use most, by area:

- **Account**: `getCurrentUser`, `getHealth`, `createApiKey`, `listApiKeys`.
- **Datasets**: `getAllDatasets`, `getDataset`, `getDatasetFields`, `uploadCsv`,
  `uploadDatasetJson`, `executeQuery` (SQL with the `[datasetId]` shortcut),
  `queryDatasetByTask` (SQL with `{table}`).
- **Pipelines**: `listStages`, `getStage`, `suggestStages_1`, `manifestValidate`,
  `manifestApply`, `saveGeneratedPipeline`, `pipelineDraftPut` (Pipeline Designer draft slot).
- **Projects & jobs**: `getAllProjects`, `createProject`, `getProjectJobs`, `executeJob_1`
  (Spark by default; `engine` = scrapy, hybrid, temporal, slurm), `executionStatus`,
  `executionLogs`, `executionOutput`.
- **Agents (Agent Studio)**: `listProfiles`, `getProfile`, `createProfile`, `updateProfile`,
  `agentProfileDraftPut`, `start` (run as a Ray job), `listExecutions`,
  `scheduleAgentic`, `deleteAgenticSchedule`.
- **Knowledge & analytics**: `ragQuery_1`, `ragStatus_1`, `createAnalyticsReport`,
  `getAnalyticsReport`, `listAnalyticsReports`.
- **Admin**: `createCloudCredential`, `getAllCloudCredentials`, `getAllAgents`, `createAgent`, …

Vertical apps (App Builder) and AI Agent Deploy (dedicated chat servers) are used
through the REST API (`https://api.webrobot.eu/api/webrobot/api/...`), as the
`webrobot-app-builder` skill shows.

---

## Repository layout

```
.claude-plugin/marketplace.json  Marketplace manifest (lists plugins/webrobot)
.mcp.json                        Stand-alone MCP server entry (for local dev)
plugins/webrobot/                The plugin submitted to the Claude directory
  .claude-plugin/plugin.json     Plugin manifest (userConfig api_key + MCP server)
  README.md
  skills/
  webrobot-setup/               Connect + task → tool map (start here)
  webrobot-overview/            Platform overview skill
  webrobot-datasets/            Datasets, upload, SQL
  webrobot-agents/              Agent Studio: agents, teams, background runs, schedules
  webrobot-app-builder/         Vertical apps: manifest, publish
  webrobot-app-hosting/         Generic app hosting (preview)
  webrobot-pipeline/            Pipeline authoring skill
  webrobot-cli/                 CLI usage skill
  webrobot-admin/               Admin operations skill
  webrobot-plugin-dev/          ETL stage + REST plugin dev skill
  webrobot-python-extension/    Python Extensions skill
  webrobot-frontend-plugin-dev/ Dashboard UI plugin skill
  webrobot-sdk-java/            Java/JVM SDK skill
  webrobot-sdk-nodejs/          Node SDK skill
  webrobot-sdk-python/          Python SDK skill
mcp-server/
  server.py                     Local FastMCP server (offline/self-hosted alternative)
  requirements.txt              Single dep: mcp>=1.0.0
```

---

## Development

The plugin has no build step. Local iteration:

1. Edit a `plugins/webrobot/skills/<name>/SKILL.md` or `mcp-server/server.py`.
2. In Claude Code, reload the plugin (`/plugin reload webrobot`).
3. Try the slash command or call the MCP tool.

The MCP server can also be run stand-alone for debugging:

```
python3 mcp-server/server.py
```

(Stdio MCP transport; pipe a `tools/list` request to confirm the tools
load and credentials resolve.)

To add a new skill, create `plugins/webrobot/skills/<new-name>/SKILL.md` with the
standard frontmatter:

```yaml
---
name: <slug>
description: <one-line description of when this skill applies>
---
```

Pull requests welcome — see the [WebRobot organization](https://github.com/WebRobot-Ltd)
for related repositories (ETL engine, CLI, SDKs, dashboard, portal).

---

## License

MIT. See `LICENSE` (or `.claude-plugin/plugin.json` `license` field).

Maintained by [WebRobot Ltd](https://webrobot.eu) — ceo@webrobot.eu.
