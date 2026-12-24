# WebRobot AI Lab — plugin for Claude Code

Drive the [WebRobot](https://webrobot.eu) data and agent platform from Claude: build and run data
pipelines over public web pages, files and open-data APIs; query the datasets they produce; design,
run and schedule agents that work on those datasets; fine-tune open-weight models on your data and
serve them; publish vertical apps; host your own containers (preview); and run it all on
WebRobot's cloud or on your own (BYOC).

The plugin is a set of skills plus the hosted WebRobot MCP server `https://mcp-data.webrobot.eu/mcp`.
You need a WebRobot account: Claude opens the WebRobot sign-in page and, after you choose Connect,
works in your organization with your role. You can disconnect Claude at any time from your
profile in the WebRobot console. Leave the plugin's **WebRobot API key** field empty to sign in; fill it
(`key_id:secret`, from **Developer → API**) only if you prefer an API key.

Ask Claude "who am I on WebRobot?": the `webrobot-setup` skill shows your organization and role.

## Skills

| Skill | Use it for |
|---|---|
| `webrobot-setup` | Connecting, checking the account, finding the right tool for a task |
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
server. Requests go to WebRobot with the access you gave Claude when you signed in; the data stays in your WebRobot organization.
Privacy policy: https://www.webrobot.eu/trust/privacy

## License

MIT. Source: https://github.com/WebRobot-Ltd/claude-code-webrobot-skills
