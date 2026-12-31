---
name: "webrobot-agents"
description: "Build, run and schedule WebRobot agent profiles (Agent Studio) that work on datasets produced by WebRobot pipelines: the profile spec (model, instructions, inputs, WebRobot MCP tools), create/update/draft, versions, linking a profile to a pipeline agent, runs with a budget, status/logs/cancel, cron schedules and post-job triggers. Use when the user wants to create, edit, run, schedule or debug an AI agent or multi-agent team on WebRobot."
argument-hint: "[what the agent should do with which dataset, or \"run/schedule profile N\"]"
user-invocable: true
---

# WebRobot agent profiles (Agent Studio)

An **agent profile** is a spec stored in the organization: one or more **crews** (agents) with their model,
instructions and tools, plus an **orchestration** (how they hand work to each other). A run executes the profile on
WebRobot's agent runtime and stores the output of every node.

**Agents work on data, not on the live web.** The data an agent reads comes from datasets produced by WebRobot
pipelines (see `webrobot-pipeline`) or uploaded by the user (see `webrobot-datasets`). Build and run the pipeline
first, then give the agent the dataset or task id and let it query it through the WebRobot MCP tools.

All tools below belong to the plugin's `webrobot` MCP server. Call `getCurrentUser` first to check the connection,
the organization and the role.

## Rules enforced by the server

`agentProfileCreate`, `agentProfileUpdate`, `agentProfileDraftPut`, `agentRun`, `agentSchedule` and `AgenticProfile`
documents in `manifestApply` return `{"error": "SPEC_REFUSED", "detail": [...]}` when the spec:

- lists in `mcp_servers` a server other than `https://mcp-pro.webrobot.eu/mcp` or one of your own apps on `*.webrobot.eu` (other WebRobot endpoints are refused);
- lists a local (stdio / `command`) MCP server;
- turns permission prompts off through `permission_mode` (not allowed).

The only MCP server an agent should list is WebRobot's own: `https://mcp-pro.webrobot.eu/mcp`. Fix the spec and
retry; do not try to work around the refusal.

## Roles

| Action | Roles |
|---|---|
| list/get profiles, executions, status, logs; read drafts | viewer, developer, admin |
| create/update/delete profiles, `agentRun`, `cancel`, `profileVersions` | developer, admin |
| `agentSchedule`, `deleteAgenticSchedule`, `createTrigger`, `listTriggers`, `deleteTrigger` | admin |

## The spec

`agentProfileCreate` / `agentProfileUpdate` take the spec as **YAML text** in `specYaml` (JSON is valid YAML too).

```yaml
profile: price-watch-analyst          # code name
display_name: Price watch analyst     # optional
crews:
  - id: analyst                       # crew id = node id
    engine: agent_sdk                 # agent_sdk | crewai | autogen
    model: claude-sonnet-5-5          # crewai uses llm_default (LiteLLM id, e.g. anthropic/claude-sonnet-5-5)
    system_prompt: >-
      You analyse a product price dataset with SQL through the webrobot tools.
      Use only figures you queried. Answer in Markdown.
    goal_template: "Dataset {dataset_id}. {goal}"   # placeholders = the run's inputs; default "{goal}"
    mcp_servers:
      - name: webrobot
        type: http
        url: https://mcp-pro.webrobot.eu/mcp
        allow: [getDataset, getDatasetFields, executeQuery, queryDatasetByTask, getDatasetInfoByTask]   # or "all"
    disallowed_tools: [Bash, Read, Write, Edit, WebFetch, WebSearch]
    max_turns: 10
    max_budget_usd: 0.5
    variables:                        # optional; bind: env | prompt | both; "secret": true hides the value
      - { name: CURRENCY, label: Currency, default: EUR, bind: prompt }   # used as {{CURRENCY}} in system_prompt
orchestration:
  type: dag
  entry: analyst
  nodes: [ { id: analyst, crew: analyst } ]
  edges: []
```

- **Model**: agent_sdk → `claude-sonnet-5-5` (default), `claude-opus-5-5`, `claude-haiku-5-5`; autogen also open-weight
  ids such as `openai/gpt-oss-120b`.
- **Instructions**: `system_prompt` (role and rules) + `goal_template` (the per-run task built from the inputs).
- **Inputs**: the keys of `agentRun`'s `inputs` object (e.g. `goal`, `dataset_id`, `task_id`) fill the placeholders of
  the entry node's `goal_template`.
- **Datasets**: pass the dataset id (or the producing task id) as an input; the agent reads it with `getDataset`,
  `getDatasetFields`, `executeQuery` (`SELECT ... FROM [<datasetId>]`) or `queryDatasetByTask` (`{table}`).
- **Tools**: the WebRobot MCP server above, with an explicit `allow` list. Runs are unattended on the
  platform, so the runtime enforces that list: every tool outside it, and everything in `disallowed_tools`,
  is blocked whatever the model tries. Leave `permission_mode` unset.

**Orchestration**
- `dag`: `nodes` (one per crew, `id == crew`), `edges` `{from, to, pass?}`, `entry`. Nodes run in topological order.
  An entry node receives the run's `inputs`; a node with incoming edges receives its parents' outputs
  (`{"<parent id>": "<text>"}`), so its `goal_template` must use `{<parent id>}`, not `{goal}`. Every edge fires.
  Always write `nodes` explicitly.
- `swarm`: `{type: swarm, agents: [{crew, replicas}], lead?, seed_tasks?, max_seconds}`: parallel agents on a shared
  task board.

## Profile tools

| Action | Tool | Notes |
|---|---|---|
| List | `listProfiles` | `enabledOnly`, `surface` (chat / background) |
| Get | `getProfile` (`id`) | instructions, tools, model |
| Create | `agentProfileCreate` | `name`, `specYaml`, `description?`, `enabled?` → profile with `id` |
| Update | `agentProfileUpdate` | `id` + changed fields (`specYaml`, `name`, `description`, `enabled`); saves a new version. Locked marketplace clones refuse spec edits |
| Versions | `profileVersions` (`id`) | earlier specs, newest first, to restore one with `agentProfileUpdate` |
| Delete | `deleteProfile` (`id`, `force?`) | 409 with linked agent ids unless `force: true` |
| Pipelines linked to it | `listAgentsForProfile` (`id`) | reverse of the link below |
| Cached pipeline | `getCachedPipeline` (`id`) | whether the profile already has a validated pipeline it can replay |
| Declarative | `manifestApply` | `kind: AgenticProfile` documents, same rules as above |

### Draft (proposal shown in Agent Studio)

`agentProfileDraftPut` `{profileSpec: <spec object>, context?, note?}` writes a **proposal**, not a profile: the user
sees it in console › Agent Studio with Apply / Discard. Read it with `agentProfileDraftGet` (`context`; 204 = none),
clear it with `agentProfileDraftDelete`. Use the draft when the user wants to review in the studio; use
`agentProfileCreate` when they ask to save.

### Link a profile to a pipeline agent

A pipeline agent (saved pipeline, from `getAllAgentsAcrossCategories` / `getAgentById`) can be bound to a profile, so
executing the agent starts that profile: `setAgenticProfileLink` `{agentId, body: {agentic_profile_id: <profileId>}}`
(`null` unlinks). Each such execution is an agent run and costs credits: tell the user. Read the
link with `getAgenticProfileLink` (`agentId`).

## Running

1. Tell the user the budget and get their OK: runs cost credits.
2. `agentRun` `{profileId, inputs: {goal: "...", dataset_id: 123}, maxBudgetUsd: 0.5, maxTurns?, projectId?, runOn?}` →
   execution id (`eid`). The run is asynchronous.
3. Follow it:

| Tool | Returns |
|---|---|
| `status` (`eid`) | persisted status (PENDING → RUNNING → COMPLETED / FAILED / CANCELLED), `result`, error message, token usage |
| `executionLogs_1` (`eid`, `tail?`) | runner transcript (assistant text, tool calls and results) |
| `listExecutions` (`limit?`) | the organization's recent runs with status and cost |
| `cancel` (`eid`) | stops the run (time used so far is charged) |

`result` is a JSON string `{"<node id>": {"<crew id>": "<text>"}}`, one entry per DAG node: parse it and read the
terminal node(s). Poll `status` every 5-10 s; the first run can take a few minutes to start.

`runOn` (BYOC plans and the BYOC trial) chooses where the run is executed: `auto` (default: the organization's own computer
when one is connected in Local Computers, otherwise its own cloud), `my_computer` (only that computer; refused when it is
off, busy or too small) or `cloud` (a temporary machine in the organization's own cloud account, also when a computer is
connected; paid by the user there, so ask first). In a schedule, `my_computer` fails whenever the computer is off.

## Schedules (cron)

Ask the user first: every scheduled run costs credits.

`agentSchedule` `{name, cronExpr, profileId, inputs?, maxBudgetUsd?, enabled?, runOn?}`:
- `cronExpr` is standard 5-field cron in **UTC** (e.g. `"0 7 * * 1"` = Mondays 07:00).
- Same `name` again updates the schedule; `enabled: false` removes it.
- `deleteAgenticSchedule` `{name}` removes it. There is no list tool: keep the names.

## Triggers (run a profile after a job)

Two ways to start an agent when data is ready:

- **From the pipeline itself**: link the profile to the pipeline agent with `setAgenticProfileLink` (above), so
  executing that agent's job starts the profile.
- **Webhook trigger**: `createTrigger` (admin) `{label, engine: "agentic", profileId}` (or `engine: "etl"` +
  `projectId` + `jobId` to start a job) issues a token, returned **once**: give it to the user, who stores it in the
  system that fires the run (e.g. their own workflow, once its job has finished). The token is bound to the profile
  and the organization. `listTriggers` lists triggers (never the token); `deleteTrigger` (`id`) revokes one.

## Example: pipeline output → analyst → weekly schedule

1. Run the pipeline (`webrobot-pipeline`) and get its output: `getLatestPipelineOutput` `{pipeline: "<name>"}` →
   `taskId`, `outputDatasetId`.
2. `agentProfileCreate` `{name: "price-watch-analyst", specYaml: "<spec above>"}` → `id`.
3. Tell the user the budget, then `agentRun` `{profileId: <id>, inputs: {dataset_id: <outputDatasetId>, goal:
   "Top 10 price drops this week with a short comment"}, maxBudgetUsd: 0.5}`.
4. Poll `status`; read `JSON.parse(result).analyst.analyst`.
5. If the user wants it weekly: `agentSchedule` `{name: "weekly-price-report", cronExpr: "0 7 * * 1", profileId:
   <id>, inputs: {...}, maxBudgetUsd: 0.5}`.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `SPEC_REFUSED` | an MCP server other than `mcp-pro.webrobot.eu` or your own apps, a local MCP server, or a `permission_mode` that turns prompts off: remove it |
| 402 `credits_exhausted` | the organization's wallet is empty: buy credits |
| Profile is disabled (400) | `agentProfileUpdate` `{id, enabled: true}` |
| Downstream node got `{parent}` literally / empty | its `goal_template` must name the parent crew id; `{goal}` reaches only entry nodes |
| Run completed with no outputs | write `orchestration.nodes` explicitly |
| Agent says a tool is not allowed | add it to the server's `allow` list, or use `allow: all` |
| Agent has no data to work on | run the pipeline first and pass the dataset / task id in `inputs` |
