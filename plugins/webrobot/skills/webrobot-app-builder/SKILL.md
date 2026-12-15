---
name: "webrobot-app-builder"
description: "Design, save and publish WebRobot vertical apps (App Builder): the VerticalApp manifest (agents, views, data, input form, approvals, schedules, auth, branding, billing), saving the App Builder draft with verticalAppDraft, publishing to https://<slug>.webrobot.eu with verticalAppPublish after the user agrees, and listing, reading or deleting apps. Use when the user wants to build or change an AI-agent web app served by WebRobot."
argument-hint: "[app description, or \"publish/show/delete app <slug>\"]"
user-invocable: true
---

# WebRobot App Builder (vertical apps)

A **vertical app** is a web app built around AI agents, described by one **VerticalApp manifest** and served by
WebRobot at `https://<slug>.webrobot.eu`. End users sign in by email link, run the app's agents and, if the app
charges, pay the tenant.

The app's agents are normal agent profiles (see `webrobot-agents`) and, like them, work on data from WebRobot
pipelines and datasets, not on the live web. UI: console › App Studio.

All tools below belong to the plugin's `webrobot` MCP server. Call `getCurrentUser` first (organization and role).

## Rules enforced by the server

`verticalAppDraft` and `verticalAppPublish` return `{"error": "SPEC_REFUSED", "detail": [...]}` when the manifest:

- declares external HTTP egress (`spec.egress.hosts`): not allowed;
- lists an MCP server not on `*.webrobot.eu` (agents may use only WebRobot's own, `https://mcp-data.webrobot.eu/mcp`),
  or a local (stdio) MCP server;
- turns permission prompts off through `permission_mode` in an inline agent: not allowed.

Remove the offending part and retry. Apps built here get their data from WebRobot datasets and pipelines.

## Tools

| Action | Tool | Notes |
|---|---|---|
| List apps | `list_17` (`organizationId?`) | slug, URL, preview URL, custom domains |
| Get one | `get_7` (`slug`) | draft and published manifest, publish state, version |
| Save draft | `verticalAppDraft` (`slug`, `manifest`, `layout?`) | `manifest` is the manifest **object**. First save claims the slug for the organization (409 if taken) and opens the preview `https://preview-<slug>.webrobot.eu` (admins only; agents do not run there) |
| Publish | `verticalAppPublish` (`slug`, `manifest`, `publishState?`, `runtimeCredentialId?`) | **ask the user first**: the app goes live at `https://<slug>.webrobot.eu` |
| Delete | `delete_6` (`slug`) | admin; the app stops being served, profiles and jobs it created stay |
| Runtime list | `runtimeList` | runtime service token only; not for users |

Roles: developer = save drafts and publish updates; **admin** = first publish, delete.

## Flow

1. Agree with the user what the app does, its input form and which datasets its agents read.
2. Build the data first (`webrobot-pipeline` / `webrobot-datasets`) if the agents need it.
3. Write the manifest and save it with `verticalAppDraft`; show the user the preview URL.
4. For publishing, the agents must be real profiles: create each with `agentProfileCreate` (see `webrobot-agents`)
   and replace `profile: {inline: ...}` with `profile: {ref: <profileId>}`. A manifest published with inline
   profiles would have agents that cannot run. The first publish of a new app is best done from App Studio's
   **Publish** button, which also creates the app's runtime credential; later updates can use `verticalAppPublish`.
5. Ask the user, then `verticalAppPublish`. Confirm the URL with `get_7`.

Slug: `^[a-z][a-z0-9-]{1,38}[a-z0-9]$` (3-40 chars), fixed after the first save. Keys: lower case, digits, `_`, `-`.

## Manifest shape

```yaml
apiVersion: webrobot.eu/v1alpha1      # exact
kind: VerticalApp                     # exact
metadata: { slug, displayName, tagline?, description?, langs?, defaultLang?, timezone? }   # slug + displayName required
spec:                                 # pattern + agents required; unknown keys are errors
  pattern: report | chat | dashboard | pipeline
```

| `spec` key | Purpose |
|---|---|
| `agents[]` | `key`, `role` (main/helper/scheduled/analyst/designer/setup), `profile: {inline: <spec>}` or `{ref: <profileId>}` (exactly one), `goalTemplate`, `output`, `mcpServers` (WebRobot's only), `delegates`, `awaits`, `memory`, `writesTo`, `context`, `when`, `limits` |
| `teams[]` | `mode: sequence` (`steps[{agent, after?}]`, acyclic) or `swarm` (`lead`, `members`); members must be inline agents, so publish apps with teams from App Studio |
| `inputForm` | `fields[]` (`name`, `type`, `required`, `options`, `dependsOn`, ...) for `report` runs |
| `views[]` | `type`: new_run, run, history, report, chat, review, table, cards, chart, dashboard, tabs, account, admin, page, list, approvals, instances; `source`: `run`, `agent:<k>`, `collection:<c>`, `job:<j>`; `roles`, `nav` |
| `data` | `collections[]` (`name`, `ownedBy`: user/instance/app/shared/org, `fields`), `jobs[]` (WebRobot pipelines: `pipeline.ref/inline`, `schedule`, `ingestTo`) |
| `auth` | `method: magic_link`, `roles[]` (`assignedBy`: admin_emails/admin/signup/invite/derived), `anonymous: {views, agents}` |
| `approvals[]` | human checkpoints: `key`, `role` (a staff role, never the signup role) or `decidedBy: requester`, `timeoutMinutes`, `onTimeout`; an agent must list it in `awaits` |
| `triggers[]` | `on`: one of `cron` / `collection` (+`op`, `where`) / `approval`; `start`: one of `agent` / `team` / `job`; `goal` |
| `schedules[]` | `cron` (UTC), `agent` or `job`, `goal` |
| `templates[]` | per-user agent instances (`agent`, `params`, `schedule`), shown by an `instances` view |
| `billing` | `modes` (free/credits/subscription/per_transaction), `signupCredits`, `costs` (`agent:<key>`: credits), `packs`, `plans`, `platformFeePct` |
| `branding`, `header`, `limits`, `domains` | look, rate limits, custom domains |

Not available from here: `spec.egress` (external HTTP hosts) and app tools that call external APIs.

`goalTemplate` placeholders: form fields `{field}` and `{field_label}`, built-ins `{message}`, `{history}`, `{lang}`,
`{date}`, `{user}`, `{goal}`; optional block `{?notes}...{/notes}` (must be closed).

**Scheduled agents.** `spec.schedules` runs inside the published app. To run one of the app's profiles on a cron at
platform level, use `agentSchedule` (see `webrobot-agents`) after asking the user: every run costs credits.

**`serviceHours` costs money.** It keeps a dedicated chat host running for the whole declared slots so chat answers
arrive immediately, and the organization pays for those hours whether or not anyone chats. Add it only when the user
asks for instant chat answers, with the narrowest slots.

## Minimal manifest (validates)

```yaml
apiVersion: webrobot.eu/v1alpha1
kind: VerticalApp
metadata:
  slug: visit-brief
  displayName: Visit Brief
  tagline: A one-page pre-visit summary from the patient's own words.
  langs: [en]
  defaultLang: en
  timezone: Europe/Rome

spec:
  pattern: report

  branding:
    theme: light
    palette: { primary: "#14324a", accent: "#c0522b", background: "#faf7f2", foreground: "#1b1f24" }

  auth:
    method: magic_link
    anonymous: { views: [home] }
    roles:
      - { key: admin, assignedBy: admin_emails }
      - { key: user, assignedBy: signup }

  limits:
    - { action: run, per: user, max: 10, window: day, roles: [user] }

  agents:
    - key: writer
      role: main
      description: Turns the patient's notes into a structured pre-visit summary.
      profile:
        inline:                      # for the draft; replace with {ref: <profileId>} before publishing
          display_name: Visit Brief writer
          crews:
            - id: writer
              engine: agent_sdk
              model: claude-sonnet-5-5
              max_turns: 4
              max_budget_usd: 0.3
              disallowed_tools: [Bash, Read, Write, Edit, Glob, Grep, NotebookEdit, WebFetch, WebSearch]
              system_prompt: >-
                You write a one-page pre-visit summary for a physiotherapist. Title "# Pre-visit summary".
                Sections: ## Complaint, ## History, ## Red flags to check, ## Questions for the visit.
                Under 300 words. Never diagnose; say plainly what is missing.
      goalTemplate: |-
        Body area: {area_label}
        Patient notes: {notes}
        Write the summary in the language with ISO code {lang}.
      output: markdown

  inputForm:
    title: New summary
    fields:
      - name: area
        type: select
        required: true
        label: Body area
        options:
          - { value: back, label: Back }
          - { value: knee, label: Knee }
          - { value: shoulder, label: Shoulder }
      - { name: notes, type: textarea, required: true, maxLength: 1500, label: What happened and how it feels }

  views:
    - key: home
      type: page
      nav: false
      content: "# Visit Brief\nDescribe your problem before the visit: you get a one-page summary to bring along.\n\n[Sign in to start](/login)"
    - { key: new, type: new_run, title: New summary, roles: [user, admin] }
    - { key: history, type: history, title: My summaries, source: run, roles: [user, admin] }
    - { key: report, type: report, source: run, printable: true, nav: false }
    - { key: account, type: account, title: Credits, roles: [user] }

  billing:
    modes: [credits]
    signupCredits: 50
    costs:
      agent:writer: 10
    packs:
      - { key: small, credits: 200, price: 5 }
```

Pass it to `verticalAppDraft` as an object (`manifest: {apiVersion: ..., kind: ..., ...}`). When converting YAML,
keep `on:` as a string key (YAML 1.1 loaders turn it into `true`).

Optional blocks that also validate in `spec` of this app (with a second agent `digest`, `role: scheduled`,
`awaits: [refund]`, inline profile):

```yaml
  schedules:
    - { agent: digest, cron: "0 7 * * 1", goal: "Summarise last week's visit briefs for the clinic." }
  approvals:
    - { key: refund, title: Refund request, role: admin, fields: [reason, amount], timeoutMinutes: 1440, onTimeout: reject }
  triggers:
    - key: new_feedback
      on: { collection: feedback, op: insert }
      start: { agent: digest }
      goal: "New feedback {record.id}: {record.text}. Classify it in one line."
  data:
    collections:
      - { name: feedback, ownedBy: org, fields: [{ name: text, type: text }] }
```

## Common errors

| Message | Fix |
|---|---|
| `SPEC_REFUSED` | remove `spec.egress`, non-WebRobot or local MCP servers, a `permission_mode` that turns prompts off |
| `/spec: must NOT have additional properties` | typo or unknown key in `spec` |
| `/spec/agents/0/profile: must match exactly one schema in oneOf` | keep exactly one of `ref` / `inline` |
| `view <v>: unknown source '<src>'` | declare the agent / collection / job it names |
| `approval <a>: the approver role '<r>' is given at signup` | use an `admin_emails`/`admin`/`invite`/`derived` role, or `decidedBy: requester` |
| `approval <a>: no agent awaits it` | add it to an agent's `awaits` |
| `trigger <t>: <agent> writes <coll>, which starts it — add a where filter` | add `on.where` or use `op: update` |
| `data.collections: '<c>' is a reserved name` | rename (users, runs, chats, sessions, memory, ... are reserved) |
| `team <t>: agent <a> must be inline to be part of a team` | inline the member's profile |
| 409 slug already taken | pick another slug |
