# WebRobot AI Lab — plugin for OpenClaw and Claude Code

Drive the [WebRobot](https://webrobot.eu) data and agent platform from your AI agent: build and run
data pipelines (web, files, databases, open-data APIs) on Spark or Scrapy, on the shared cluster, on
ephemeral VMs or on EuroHPC; query the datasets they produce; design, run and schedule agents and
teams; publish vertical apps; fine-tune open-weight models; and work with knowledge bases and
analytics reports.

The plugin is a set of skills plus the hosted WebRobot MCP server (`https://mcp-full.webrobot.eu/mcp`,
listed in the official MCP Registry as `eu.webrobot/webrobot`). It works with any model the agent
runs, including open-weight models behind an OpenAI-compatible endpoint. You need a WebRobot API key
(`key_id:secret`): create one in the WebRobot console under **Developer → API → Request New API Key**.
Everything the key does stays inside its organization and is limited by its role.

## Install in OpenClaw

The plugin installs in [OpenClaw](https://openclaw.ai) as a bundle: the skills load as OpenClaw
skills. From ClawHub:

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

## Install in Claude Code

```
/plugin marketplace add WebRobot-Ltd/claude-code-webrobot-skills
/plugin install webrobot@webrobot
```

Claude Code asks for your **WebRobot API key** when the plugin is enabled. Create one in the
WebRobot console under **Developer → API → Request New API Key** and paste it as `key_id:secret`.
The key is stored as a secret and sent only to the WebRobot MCP server
(`https://mcp-full.webrobot.eu/mcp`). Everything it does stays inside the key's organization and
is limited by its role.

Check the connection with `/mcp` (the `webrobot` server should be connected), then ask Claude
"who am I on WebRobot?" — the `webrobot-setup` skill verifies the key and your organization.

## Skills

| Skill | Use it for |
|---|---|
| `webrobot-setup` | Connecting, checking the key, finding the right tool for a task |
| `webrobot-overview` | What the platform does and how its parts fit together |
| `webrobot-pipeline` | Writing, validating and running pipelines (stages, selectors, multi-source match) |
| `webrobot-datasets` | Uploading, querying and exporting datasets |
| `webrobot-agents` | Agent Studio agents and teams, background runs, schedules |
| `webrobot-app-builder` | Vertical apps from a description to a live app |
| `webrobot-app-hosting` | Host your own containers on a cluster in your Hetzner account (preview) |
| `webrobot-admin` | Organizations, users, keys, plans (admins) |
| `webrobot-cli` | The WebRobot command-line tool |
| `webrobot-plugin-dev`, `webrobot-frontend-plugin-dev`, `webrobot-python-extension` | Extending the platform |
| `webrobot-sdk-python`, `webrobot-sdk-nodejs`, `webrobot-sdk-java` | Calling the API from your own code |

## Data handling

The plugin has no code of its own: it is a set of skills and the address of the hosted WebRobot
MCP server. Requests go to WebRobot with your key; the data stays in your WebRobot organization.

## License

MIT — see the repository's README. Source: https://github.com/WebRobot-Ltd/claude-code-webrobot-skills
