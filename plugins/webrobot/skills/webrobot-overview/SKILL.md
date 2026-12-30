---
name: "webrobot-overview"
description: "Overview of the WebRobot platform — what it is, Pipeline Designer, Agent Studio, App Builder, fine-tuning and model serving, app hosting, datasets and analytics, delivery modes (SaaS vs BYOC) and pricing. Use when the user asks WHAT WebRobot is, how it differs from other tools, which plan fits, or how the pieces fit together. Hands-on tasks go to the dedicated skills."
argument-hint: "[topic, e.g. \"pricing\", \"Agent Studio\", \"fine-tuning\", \"vs Apify\"]"
user-invocable: true
---

# WebRobot — Platform Overview

Answer high-level questions from the facts below; be direct and concise. For hands-on work, hand off to the dedicated skill.

## In one line

WebRobot turns data from public web pages, files, databases and open-data APIs into pipelines, AI agents and published apps, described in plain language and run on machines that exist only while a job runs. The point for the customer is a sharp cut in the cost and time of building and running data and agent workloads.

## Product areas

| Area | What it does | Skill |
|------|--------------|-------|
| **Pipeline Designer** | ETL pipelines (manifest YAML) built from a conversation, validated on a sample and run as jobs on distributed Spark. | `webrobot-pipeline` |
| **Datasets** | Uploaded inputs and job outputs, queryable with SQL. | `webrobot-datasets` |
| **Agent Studio** | AI agents (agent profiles) that work on the organization's datasets with WebRobot's own tools; run on demand with a budget, on a schedule, or after a job finishes. | `webrobot-agents` |
| **Fine-tuning & model serving** | LoRA/QLoRA fine-tuning of open-weight models on a dataset, evaluation against the base model, and serving the result behind an OpenAI-compatible gateway. Training is part of the Business plan. | `webrobot-fine-tuning` |
| **App Builder** | Generates a vertical app from a description (declarative manifest + runtime) and publishes it at `<slug>.webrobot.eu`. | `webrobot-app-builder` |
| **App Hosting** (preview) | Containers and Kubernetes apps on a dedicated cluster in the customer's cloud account, described by a manifest. | `webrobot-app-hosting` |
| **Analytics** | Saved analysis reports over the organization's datasets; sentiment views over collected text. | `webrobot-setup` (tool map) |
| **Python extensions** | Custom row or dataframe logic inside a pipeline, without writing Scala. | `webrobot-python-extension` |

Organizations, users, API keys, billing, cloud-credential secrets and knowledge bases are managed in the WebRobot console (https://www.webrobot.eu), not through this plugin.

## How it runs

- Pipelines run on **Apache Spark** on Kubernetes, for volumes one machine cannot hold.
- Agent runs, model training and model serving run as isolated jobs; GPU work runs on rented GPUs for the duration of the job only.
- Every organization is isolated: an API key sees and changes only its own organization's data.

## Delivery modes

| Mode | What it means |
|------|---------------|
| **SaaS** | WebRobot runs everything on its cloud. Monthly base plus prepaid, metered credits for the compute, storage and AI a run actually uses. |
| **BYOC** (your own cloud) | Run machines are created in the customer's own cloud account and destroyed when the run ends; the customer pays the provider directly and WebRobot adds no mark-up on compute. Data stays in the customer's infrastructure. |
| **BYOC Hard / dedicated cluster** | A dedicated cluster on the customer's servers, for enterprises and institutions, after security checks. |

BYOC is the cheapest way to run at scale; SaaS needs no infrastructure on the customer's side. Check or set the mode's run preferences with `byocStatus` / `byocSetRunPreferences` (`webrobot-setup`).

## Pricing (self-serve, per month)

| Plan | Price | Highlights |
|------|-------|-----------|
| **Starter** (SaaS or BYOC) | €9 | Distributed Spark and the lightweight engine, single agents in the background / on schedule / on events, all studios, REST API, CLI and MCP, a conversational agent for site and Telegram. One VM at a time. Limits: 1 background agent, 2 projects, 3 pipelines, 100 job runs a month, 1 published app. |
| **Growth** (SaaS or BYOC) | €29 | Everything in Starter, up to 4 VMs at a time. Limits: 5 background agents, 10 projects, 20 pipelines, 1,000 job runs a month, 3 published apps. |
| **Pro** (SaaS or BYOC) | €99 | Everything in Growth, up to 15 VMs at a time, multi-agent teams, Python extensions and plugins. Python extensions. Limits: 20 background agents, 50 projects, 100 pipelines, 10,000 job runs a month, 10 published apps. |
| **Business** (SaaS or BYOC) | €169 | Everything in Pro, up to 28 VMs at a time. On request for now: https://www.webrobot.eu/contact No limit on agents, projects, pipelines and job runs; 30 published apps. The only plan with training of your own models (fine-tuning); GPUs are paid separately. |
| **Managed Kubernetes** (coming soon) | €35 per node | Not launched yet, waiting list open. On the customer's cloud: minimum 3 nodes. On WebRobot's cloud: plus the nodes at cost +30%. |
| **BYOC Hard / dedicated cluster** | On request | No public price. |

When a plan limit is reached the API answers 403 `plan_limit_reached` with a message that names the plan to move to: tell the user, do not retry. What already exists keeps working; job runs restart on the first of the month. `/dashboard/plans` changes plan.

Prices exclude VAT; current prices and conditions are at https://www.webrobot.eu/pricing. SaaS usage is billed as prepaid credits (1 credit = €0.01) on top of the base. Every plan is self-service: support comes from the AI assistant in the console, and human help is a separate consultancy, not part of any plan. Registration is currently by invite. Do not quote other prices, SLAs or certifications.

### Accounts, credits and the €1 trial

- **SaaS:** WebRobot provides the machines and the other resources; each run is paid from prepaid credits.
- **BYOC, including the €1 trial:** runs use the cloud and AI accounts the customer connects in the console, and those providers bill the customer directly.

**Credits instead of your own resources and keys.** BYOC and trial customers can buy credits, pay as you go, when they prefer not to use their own: WebRobot's machines then replace the ones in their own cloud account, once an administrator turns that option on; WebRobot's residential proxy replaces their DataImpulse account; and the light engines, always paid in credits, need no cloud account at all. The AI model is the exception: on BYOC and on the trial, agents still use the customer's own model key. Credits are bought in the console. State the cost first and never start a paid run without a clear yes.

**The €1 trial** lasts up to 3 months and does not renew by itself. In return the customer reports every problem **as soon as they find it**, with **Report a problem** in the WebRobot console. When a run fails or a result looks wrong for a trial customer, remind them to report it and offer to write the report: what they did, what they expected, what happened. Never put access keys or personal data in it.

## Access

- **MCP**: the plugin's `webrobot` server (`https://mcp-pro.webrobot.eu/mcp`); setup and task map in `webrobot-setup`.
- **REST API and console**: https://www.webrobot.eu, docs at https://docs.webrobot.eu.

## How it differs

Web-scraping tools extract web data but do not offer distributed processing or agents over the rest of the data stack. Batch ETL tools (Airflow, dbt, Fivetran) assume the data already exists and do not acquire it. WebRobot covers acquisition, distributed processing, agents, fine-tuning and published apps in one platform, on the customer's own cloud if they want, with isolation per organization.

## Rules

- Ground answers in this document; if something is not covered, say so and point to https://docs.webrobot.eu.
- Frame benefits as cost and time reduction. Never describe the product or any usage as "free".
- Do not invent customers, partners, figures, timelines or certifications.
- Do not attempt hands-on tasks from this skill; route to the skills above.
