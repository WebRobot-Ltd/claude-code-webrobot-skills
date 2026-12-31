---
name: "webrobot-setup"
description: "Connect Claude Code to WebRobot and find the right MCP tool for a task. Covers the API key (the plugin's \"WebRobot API key\" option), verifying the connection with getCurrentUser, and a task-to-tool map (projects and jobs, pipelines, datasets and SQL, agents, fine-tuning and LLM gateway, vertical apps, app hosting, sentiment, analytics reports) with exact tool names. Use first when the user is getting started, when a WebRobot tool call fails with 401/403/404, or when you don't know which tool covers a task."
argument-hint: "[what to set up or do, e.g. \"connect my account\" or \"which tool runs a job\"]"
user-invocable: true
---

# WebRobot setup and tool map

## 1. Connect

The plugin's MCP server is called `webrobot`:

- URL: `https://mcp-pro.webrobot.eu/mcp`
- Access: the user signs in with their WebRobot account, or fills the plugin's optional **WebRobot API key** option (`key_id:secret`, sent as `X-API-Key`)

With the **WebRobot API key** option empty, Claude Code asks for the sign-in from `/mcp` → webrobot. To use a key, open `/plugin`, select `webrobot` and edit its configuration, then restart Claude Code. `/mcp` shows whether `webrobot` is connected.

The value is the key id and the secret joined by a colon (`key_id:secret`), exactly as the console shows it. The secret alone, or `key_id.secret`, answers 401. Keys are created in the console under **Developer → API**.

**Scope:** a key belongs to one organization; every tool lists, creates and queries only that organization's resources. The key's role (viewer < developer < admin) decides what it may change.

### Verify

Call `getCurrentUser` (no parameters). It returns the user, organization and role behind the key. Always do this first: if the organization is wrong, the wrong key is configured.

### Before the first run: the customer's own accounts (BYOC and trial)

Work runs on the customer's own accounts, and each provider bills the customer directly. Check with `byocStatus` how the organization runs and with `getAllCloudCredentials` that these are connected:

| What | Needed for |
|---|---|
| A cloud for the machines | The machines of pipelines and agents, created in the customer's account and deleted after the run. One key is enough: Hetzner (cheapest, recommended), Scaleway, DigitalOcean, Google Cloud or AWS. Machines use only the keys of type `hetzner`, `scaleway_vm`, `digitalocean`, `gcp_vm` and `aws_vm`; keys saved as `aws` or `gcp` are for files and models and never start one. If several are saved, the one chosen in the organization's settings is used, else Hetzner. Not needed for Spark jobs when the organization uses its own computer. |
| A model provider | Agents. Claude for the ready-made ones; Together AI, OpenAI or Groq for the ones built for their models. |
| DataImpulse, or usage credits | The proxy, only for public pages that must be read from a given country. |

If one is missing, say which one and what it is for, and send the user to Cloud Credentials in the WebRobot console. Never ask for a key in the chat. `409 trial_credentials_required` on a run means the same: its `missing` list names what to connect.

## 2. Task → tool map

Tool names come from the API's operation ids. A `_1`/`_2` suffix marks a different endpoint, not a version: use the names exactly as written here.

### Projects & jobs
| Task | Tool |
|---|---|
| List / get / create / update a project | `getAllProjects`, `getProject` (`projectId`), `createProject` (`name`, `description`), `updateProject` |
| Jobs of a project | `getProjectJobs` (`projectId`) |
| Get a job | `getJob_1` (`projectId`, `jobId`), `getJobById` (`jobId`) |
| Create a job (pipeline + optional input dataset) | `addJobToProject` (`projectId__path`, `name`, `agentId`, `inputDatasetId`) |
| Update a job | `updateJob` (`projectId__path`, `jobId`, fields to change) |
| **Run a job** | `executeJob` (`projectId`, `jobId`, `runOn?`) → `executionId` |
| Wait for the end | `waitForExecution` (`projectId`, `jobId`, `executionId`, `timeoutSec` ≤ 45, `logTail`); repeat until `terminal: true`. On success it returns `taskId` and `outputDatasetId`. |
| Status / logs | `getExecutionStatus_1`, `getExecutionLogs_1`, `getJobLogs` |
| Stop | `stopJob` (all runs of a job), `cancelJobExecution` (one execution) |
| Tasks of a job / one task | `getAllTasks` (`projectId`, `jobId`), `getTaskById` (`taskId`) |
| Latest successful output | `getLatestJobOutput` (`projectId`, `jobId`), `getLatestPipelineOutput` (`pipeline` name) |
| Schedule a project | `setProjectSchedule` (`projectId`, `cronSchedule`, `enabled`, `timezone`, `jobId`), `getProjectSchedule` |
| Metrics | `getJobMetrics`, `getProjectMetrics`, `getTaskMetrics` |

### Pipelines (details: `webrobot-pipeline`)
| Task | Tool |
|---|---|
| Browse / search stages | `listStages`, `listStages_1` (`category`, `type`, `search`) |
| One stage: arguments and YAML example | `getStage` (`name`) |
| Suggest stages for a goal | `suggestStages_1` (`intent`) |
| Curated public sources with validated recipes | `catalogSources` (`country`, `category`, `topic`, `domain`, `limit`) |
| Draft a pipeline from a description | `generatePipeline_1` (`prompt`) |
| Test-run YAML on a small sample | `wizardValidate` (`yaml`) |
| Propose YAML in the console's Pipeline Designer | `pipelineDraftPut` (`context`, `pipeline_name`, `pipeline_yaml`, `note`); `pipelineDraftGet`, `pipelineDraftDelete` |
| Save a pipeline by name (optionally run it) | `saveGeneratedPipeline` (`pipeline_name`, `pipeline_yaml`, `execute`, `datasetId`) |
| Dataset-driven variables | `inferVariables_1` (`pipeline_yaml`, `dataset_columns`), `applyVariables_1` (`pipeline_name`, `pipeline_yaml`) |
| Declarative Project / Dataset / Pipeline / Job | `manifestValidate` (`yaml`), then `manifestApply` (`yaml`) |
| Saved pipelines (stored as agents in categories) | `getAllCategories`, `getAllAgents` (`categoryId`), `getAllAgentsAcrossCategories`, `getAgent`, `getAgentById` (`agentId`), `getAgentFromName` |
| Python row transforms (details: `webrobot-python-extension`) | `generatePythonTransform_1`, `validatePythonTransform_1`, `securityCheckPythonTransform_1` |
| Column names for picked fields | `wizardSuggestFieldNames_1` (`items`, `stage_name`) |

### Datasets & SQL (details: `webrobot-datasets`)
| Task | Tool |
|---|---|
| List / get / columns / delete | `getAllDatasets`, `getDataset` (`datasetId`), `getDatasetFields` (`datasetId`), `deleteDataset` (`datasetId`) |
| Upload a CSV | `uploadDatasetJson` (`name`, `content` or `content_base64`, `filename`, `dataset_type`) |
| SQL across your datasets | `executeQuery` (`sql` with `[datasetId]` as table, `limit`) |
| SQL on one run's output | `queryDatasetByTask` (`taskId`, `sql` with `{table}`), `getDatasetInfoByTask` (`taskId`) |
| Which run produced a dataset | `getTaskByOutputDataset` (`datasetId`) |
| Tables and columns | `listTables`, `getTableColumns` |

### Agents (details: `webrobot-agents`)
| Task | Tool |
|---|---|
| List / get profiles | `listProfiles`, `getProfile` (`id`), `profileVersions` (`id`) |
| Create / update / delete | `agentProfileCreate` (`name`, `specYaml`, `description`, `enabled`), `agentProfileUpdate` (`id`, `specYaml`, …), `deleteProfile` (`id`, `force`) |
| Propose a profile in the console's Agent Studio | `agentProfileDraftPut` (`profileSpec`, `context`, `note`); `agentProfileDraftGet`, `agentProfileDraftDelete` |
| **Run a profile** (costs credits: state the budget first) | `agentRun` (`profileId`, `inputs`, `maxBudgetUsd`, `maxTurns`, `projectId`, `runOn`) → execution id |
| Run status / logs / cancel | `status` (`eid`), `executionLogs_1` (`eid`, `tail`), `cancel` (`eid`) |
| Recent runs | `listExecutions` (`limit`) |
| Schedule (ask first: each run costs credits) | `agentSchedule` (`name`, `cronExpr`, `profileId`, `inputs`, `maxBudgetUsd`, `enabled`); remove with `deleteAgenticSchedule` (`name`) |
| Webhook triggers (admin) | `listTriggers`, `createTrigger` (`label`, `engine`, `profileId` or `projectId`+`jobId`), `deleteTrigger` (`id`) |
| Link a profile to a pipeline agent | `getAgenticProfileLink`, `setAgenticProfileLink`, `listAgentsForProfile`, `getCachedPipeline` |

Agent profiles may list only MCP servers on `*.webrobot.eu`.

### Fine-tuning & LLM gateway (details: `webrobot-fine-tuning`)
| Task | Tool |
|---|---|
| Define a fine-tuning and get its cost ceiling | `manifestValidate` / `manifestApply` with `kind: FineTuning` |
| Start (after the user confirms the ceiling) / status / list / cancel | `fineTuningStart` (`id`), `fineTuningStatus` (`id`), `fineTuningList`, `fineTuningCancel` (`id`) |
| Serve an open-weight model or adapter (ask first: hourly cost) | `llmGatewayServe` (`model`, `gpu`, `hours`, `adapter`, `name`); `provider: "local"` for the user's own computer |
| Served models / stop / token usage | `llmGatewayDeployments`, `llmGatewayStop` (`execution_id`), `llmGatewayUsage` (`hours`) |

### Vertical apps (details: `webrobot-app-builder`)
| Task | Tool |
|---|---|
| List / get | `listVerticalApps`, `getVerticalApp` (`slug`) |
| Save a draft (creates the app, preview at `https://preview-<slug>.webrobot.eu`) | `verticalAppDraft` (`slug`, `manifest`, `layout`) |
| Publish at `https://<slug>.webrobot.eu` (ask first) | `verticalAppPublish` (`slug`, `manifest`, `publishState`) |
| Delete (admin) | `deleteVerticalApp` (`slug`) |


### App hosting (details: `webrobot-app-hosting`)
| Task | Tool |
|---|---|
| Manifest schema and presets | `hostingDescribeSystem` (`preset`, `image`, `domain`) |
| Check a manifest (changes nothing) | `hostingValidateSystem` (`architecture`) |
| Apply to the existing cluster (ask first) | `hostingPublishSystem` (`credentialId`, `architecture`) |
| Cluster state | `hostingClusterStatus` (`credentialId`, `system`) |

### Sentiment (read-only)
| Task | Tool |
|---|---|
| Label distribution / over time | `distribution`, `timeseries` (`bucket`, `from`, `to`) |
| Top entities / co-occurring entities | `topEntities`, `cooccurrence` (`entity`) |
| Compare entities over time | `compare` (`entities`, `bucket`) |
| Emotions / documents for drill-down | `emotions`, `documents` (`label`, `entity`, `limit`) |

### Analytics reports
| Task | Tool |
|---|---|
| List / get | `listAnalyticsReports` (`q`, `status`, `savedOnly`, `limit`), `getAnalyticsReport` (`id`) |
| Create / update / delete | `createAnalyticsReport` (`body`), `updateAnalyticsReport` (`id`, `body`), `deleteAnalyticsReport` (`id`) |

A report row is the archive of an analysis; the analysis itself is an agent run (`agentRun`), whose execution id you can store in the report.

### BYOC: run on your own cloud
| Task | Tool |
|---|---|
| How the organization runs (SaaS or BYOC), run preferences, dedicated cluster | `byocStatus` |
| Choose the cloud account and machines for runs | `byocSetRunPreferences` (`cloud_credential_id`, `vm_count`, `vm_lifecycle`): the three are saved together, so read `byocStatus` first and pass all three; confirm with the user (machines are billed by their provider) |
| Saved cloud credentials (names only, never secrets) | `getAllCloudCredentials` (`provider`), `getCloudCredentialsByProvider` (`provider`) |
| Dedicated clusters (read) | `getMyDedicatedCluster`, `listDedicatedClusters` (`status`, `license`), `getDedicatedCluster` (`id`), `listNodes` (`id`), `listNetworkNodes` (`id`) |

With BYOC on, `executeJob` needs nothing extra. When a computer of the organization is connected in Local Computers the run goes there, unless `runOn: "cloud"` is passed (`my_computer` = only there). Otherwise the run machines are created in the organization's cloud account and removed at the end; expect a few minutes of provisioning before the job starts.

**Not available in this plugin:** API keys, organizations and users, billing and credits, creating or editing cloud credentials (secrets are entered in the console only), knowledge/RAG indexes, external MCP servers are managed in the WebRobot console (https://www.webrobot.eu).

## 3. End-to-end: a CSV in, a pipeline run, results out

1. `getCurrentUser` to confirm the organization.
2. `uploadDatasetJson` (`name`, `content` = CSV text) → `datasetId`.
3. `suggestStages_1` / `getStage` to choose stages, then `manifestValidate` and `manifestApply` with Project + Pipeline + Job (`spec.input.dataset: <datasetId>`). Note the project and job ids.
4. `executeJob` (`projectId`, `jobId`) → `executionId`.
5. `waitForExecution` (`projectId`, `jobId`, `executionId`) until `terminal: true` → `taskId`, `outputDatasetId`.
6. `queryDatasetByTask` (`taskId`, `sql: "SELECT * FROM {table} LIMIT 50"`).

## 4. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| **401** on every call | The user has not signed in (`/mcp` → webrobot), or the **WebRobot API key** option is not in `key_id:secret` form or was revoked: correct it, or empty it to sign in. |
| **403** | Role too low (viewers can't create or run), or the resource belongs to another organization. Check `getCurrentUser`. |
| **404** on something visible in the console | It belongs to another organization (cross-org reads answer 404), or the id is wrong. |
| **402** on `executeJob` / `agentRun` | Out of credits or plan limit; top up in the console. |
| `manifestValidate`: "Pipeline.metadata.category is required" | Add `metadata.category: ref:<name>` to the Pipeline doc. Refs to docs in the same manifest show "not found" in validate; they resolve on apply. |
| A tool you expected is missing | It is not part of this plugin; the area is managed in the console. |
