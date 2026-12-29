# WebRobot AI Lab — plugin for Claude Code

Drive the [WebRobot](https://webrobot.eu) data and agent platform from Claude: build and run data
pipelines over public web pages, files and open-data APIs; query the datasets they produce; design,
run and schedule agents that work on those datasets; fine-tune open-weight models on your data and
serve them; publish vertical apps; host your own containers (preview); and run it all on
WebRobot's cloud or on your own (BYOC).

The plugin is a set of skills plus the hosted WebRobot MCP server `https://mcp-pro.webrobot.eu/mcp`.
Sign in with your WebRobot account, or use a WebRobot API key (`key_id:secret`, from the console under
**Developer → API → Request New API Key**). Everything stays inside your organization and is limited
by your role.

## Install

```
/plugin marketplace add https://github.com/WebRobot-Ltd/claude-code-webrobot-skills.git#full
/plugin install webrobot@webrobot
```

The `#full` picks this complete version; without it you get the standard one. Leave the **WebRobot API
key** option empty and sign in from `/mcp` → `webrobot`, or enter a key: it is stored as a secret and
sent only to the WebRobot MCP server. Then ask Claude "who am I on WebRobot?" — the `webrobot-setup` skill
verifies the key and your organization.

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
openclaw mcp set webrobot '{"url":"https://mcp-pro.webrobot.eu/mcp","transport":"streamable-http","headers":{"X-API-Key":"${WEBROBOT_API_KEY}"},"connectionTimeoutMs":30000}'
openclaw mcp probe webrobot
```

`probe` should list the WebRobot tools. The skills and the tools work with any model OpenClaw
runs, including open-weight models served behind an OpenAI-compatible endpoint.

## Skills

| Skill | Use it for |
|---|---|
| `webrobot-setup` | Connecting, checking the key, finding the right tool for a task |
| `webrobot-overview` | What the platform does and how its parts fit together |
| `webrobot-pipeline` | Writing, validating and running pipelines (stages, selectors, multi-source match) |
| `webrobot-datasets` | Uploading and querying datasets with SQL |
| `webrobot-agents` | Agent profiles, runs, schedules and triggers |
| `webrobot-fine-tuning` | Fine-tuning open-weight models on a dataset and serving them |
| `webrobot-app-builder` | Vertical apps from a description to a live app |
| `webrobot-app-hosting` | Hosting your own containers on a cluster in your cloud account (preview) |
| `webrobot-python-extension` | Inline Python transforms inside a pipeline |

## Safety

- Agents may connect only to WebRobot's own MCP servers; specs that list other servers or turn
  permission prompts off are refused by the server.
- Vertical apps published from this plugin cannot call external APIs.
- Pipelines collect public pages only: no logins, no paywalls; social platforms through their
  official APIs. Pages that need JavaScript, a regional exit or a steady session are read with a
  real browser and rotating exits; captchas are handed to a person.
- Actions that spend money (job runs, agent runs, fine-tuning, model serving, publishing) are
  confirmed with you first.

## Data handling

The plugin has no code of its own: it is a set of skills and the address of the hosted WebRobot MCP
server. Requests go to WebRobot with your key; the data stays in your WebRobot organization.
Privacy policy: https://www.webrobot.eu/trust/privacy

## License

MIT. Source: https://github.com/WebRobot-Ltd/claude-code-webrobot-skills
