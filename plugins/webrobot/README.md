# WebRobot AI Lab — plugin for Claude Code

Drive the [WebRobot](https://webrobot.eu) data and agent platform from Claude: build and run data
pipelines over public web pages, files and open-data APIs; query the datasets they produce; design,
run and schedule agents that work on those datasets; fine-tune open-weight models on your data and
serve them; publish vertical apps; host your own containers (preview); and run it all on
WebRobot's cloud or on your own (BYOC).

The plugin is a set of skills plus the hosted WebRobot MCP server `https://mcp-data.webrobot.eu/mcp`.
You need a WebRobot API key (`key_id:secret`): create one in the WebRobot console under
**Developer → API → Request New API Key**. Everything the key does stays inside its organization and
is limited by its role.

## Install

```
/plugin marketplace add WebRobot-Ltd/claude-code-webrobot-skills
/plugin install webrobot@webrobot
```

Claude Code asks for your **WebRobot API key** when the plugin is enabled. The key is stored as a
secret and sent only to the WebRobot MCP server. Check the connection with `/mcp` (the `webrobot`
server should be connected), then ask Claude "who am I on WebRobot?" — the `webrobot-setup` skill
verifies the key and your organization.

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
- Pipelines fetch public pages over plain HTTP only: no browser automation, no logins, no
  paywalls; social platforms through their official APIs.
- Actions that spend money (job runs, agent runs, fine-tuning, model serving, publishing) are
  confirmed with you first.

## Data handling

The plugin has no code of its own: it is a set of skills and the address of the hosted WebRobot MCP
server. Requests go to WebRobot with your key; the data stays in your WebRobot organization.
Privacy policy: https://www.webrobot.eu/trust/privacy

## License

MIT. Source: https://github.com/WebRobot-Ltd/claude-code-webrobot-skills
