<div align="center">

# WebRobot plugin for Claude Code

### Tell Claude what your business needs to know. Get the data, the answers, the agents that keep watching, and the app to share it.

[Install](#install) · [What you can ask](#what-you-can-ask) · [Demos](https://www.webrobot.eu/demos) · [Report a problem](https://github.com/WebRobot-Ltd/claude-code-webrobot-skills/issues)

<img src="assets/demo.gif" width="880" alt="Claude Code with the WebRobot plugin finds open public tenders that fit a software house, scores them in a table, then summarises the market by region">

<sub>A real session, cut and sped up: open public tenders scored against a company profile, from TED and ANAC open data.
<a href="https://media.webrobot.eu/sparklogs-web/media/usecase-public-tenders-claude-code.mp4">Watch the longer video</a>.</sub>

</div>

## Install

In Claude Code:

```text
/plugin marketplace add WebRobot-Ltd/claude-code-webrobot-skills
/plugin install webrobot@webrobot
```

You can also get it from the [Claude plugin directory](https://claude.ai/plugins/id/51118669-02e3-41c2-897d-3d37c971975e%40anthropic-plugin-directory),
which may carry an earlier version.

**You need a WebRobot account.** Accounts open by invitation:
**[request yours with the code `GITHUB`](https://www.webrobot.eu/register?ref=GITHUB)**.

> **Trial: €1 for up to 3 months.** Write *"€1 trial"* in the request. It runs in your own cloud account, and your
> cloud and AI model costs stay with your providers. Nothing renews by itself. Places are limited and we choose the
> participants; the full conditions are on the [request page](https://www.webrobot.eu/register?ref=GITHUB).

Once you are in, create a key in the WebRobot console, under **Developer → API → Request New API Key**, and enter it as
`key_id:secret` when Claude Code asks for it. Later you can move to one of the [plans](https://www.webrobot.eu/pricing).

To check the connection, ask: *Who am I on WebRobot?*

## What it is good for

- **Know your market:** competitors' prices, new products, tenders, vacancies and trends, collected every day from public pages and open data.
- **Get answers from your own data:** upload a file, ask in plain words, get the table.
- **Let agents do the routine:** they work on a schedule or when something happens, and tell you what changed.
- **Turn it into a product:** publish an app for your team or your customers, with sign-in and payments.
- **Have a model of your own:** train an open model on your data and check that it really does better before you use it.

## What you can ask

Ask as you would ask a colleague:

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

## What is inside

- **9 skills** covering setup, pipelines, datasets and SQL, agents (profiles, runs,
  schedules, triggers), fine-tuning and serving open-weight models, vertical apps,
  app hosting (preview), inline Python transforms and BYOC run settings.
- The hosted **WebRobot MCP server** `https://mcp-data.webrobot.eu/mcp`, which exposes
  the WebRobot API as typed tools Claude calls directly.

The plugin lives in [plugins/webrobot](plugins/webrobot/).

Everything your key does stays inside its organization and is limited by its role.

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

## Other editions

The same platform from other tools: [OpenAI Codex](https://github.com/WebRobot-Ltd/webrobot-codex-plugin) ·
[Google Antigravity](https://github.com/WebRobot-Ltd/webrobot-antigravity-plugin)

## Feedback

Something does not work, or you miss a use case? [Open an issue](https://github.com/WebRobot-Ltd/claude-code-webrobot-skills/issues).
If the plugin was useful to you, a star helps other people find it.

## License

[MIT](LICENSE).

Maintained by [WebRobot Ltd](https://www.webrobot.eu). Questions: support@webrobot.eu.
