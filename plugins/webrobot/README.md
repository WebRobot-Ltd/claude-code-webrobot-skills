# WebRobot AI Lab — plugin for Claude Code

Tell Claude what your business needs to know, and [WebRobot](https://webrobot.eu) collects the data, answers your
questions, keeps agents watching it and turns it into an app you can share. You describe the goal; there is no data
team to hire and no servers to run.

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

In detail, from Claude you can: build and run data
pipelines over public web pages, files and open-data APIs; query the datasets they produce; design,
run and schedule agents that work on those datasets; fine-tune open-weight models on your data and
serve them; publish vertical apps; host your own containers (preview); and run it all on
WebRobot's cloud or on your own (BYOC).

The plugin is a set of skills plus the hosted WebRobot MCP server `https://mcp-data.webrobot.eu/mcp`.
You need a WebRobot API key (`key_id:secret`): create one in the WebRobot console under
**Developer → API → Request New API Key**. Everything the key does stays inside its organization and
is limited by its role.

Ask Claude "who am I on WebRobot?": the `webrobot-setup` skill shows the key's organization and role.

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
