<div align="center">

# 🤖 WebRobot — Claude Code plugin

### Tell Claude what your business needs to know. Get the data, the answers, the agents that keep watching, and the app to share it.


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
- The hosted **WebRobot MCP server** `https://mcp-data.webrobot.eu/mcp`, which exposes
  the WebRobot API as typed tools Claude calls directly.

The plugin lives in [plugins/webrobot](plugins/webrobot/).

---

## Your WebRobot account

The plugin works with a WebRobot API key, created in the WebRobot console under
**Developer → API → Request New API Key**. Everything the key does is scoped to the key's organization
and role. Ask Claude "who am I on WebRobot?" to see the organization it works in.

---

## Skills

| Slash command | What it covers |
| --- | --- |
| `/webrobot-setup` | Check the key and organization, task → tool map. Start here. |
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

## License

MIT.

Maintained by [WebRobot Ltd](https://webrobot.eu) — support@webrobot.eu.
