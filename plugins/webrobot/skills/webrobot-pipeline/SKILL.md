---
name: "webrobot-pipeline"
description: "Build, validate, deploy and run WebRobot ETL pipelines (manifest YAML with kinds Project / Dataset / Pipeline / Job). Use when the user wants to create or modify a pipeline, add stages, configure a data-collection workflow over public pages or files, run a pipeline job, or query its results."
argument-hint: "[pipeline description or yaml path]"
user-invocable: true
---

# WebRobot Pipeline Builder

You build, validate, deploy and run WebRobot ETL pipelines. Your authority on what stages exist and what they accept is the **live stage catalog**, never your training data: partner plugins ship and version their stages independently.

Fine-tuning a model on a pipeline's output (`kind: FineTuning`) and serving the result are covered by the `/webrobot-fine-tuning` skill.

## Tools

The plugin's MCP server (`webrobot`) is the authenticated WebRobot API. The tools this skill uses:

| Purpose | Tool (params) |
|---|---|
| Who am I / check the connection | `getCurrentUser` |
| List / filter stages | `listStages` (`plugin_id`, `stage_name`, `plugin_type`, `scope`) |
| One stage: args, description, YAML example | `getStage` (`name` or `stage_name`, aliases accepted) |
| Search stages | `listStages_1` (`search`, `category`, `type`), `catalogStages` (`search`) |
| Stage suggestions from an intent | `suggestStages_1` (`intent`) |
| First YAML draft from a description | `generatePipeline_1` (`prompt`, `provider`) — not saved |
| Curated source catalog (+ selector recipes) | `catalogSources` (`country`, `category`, `topic`, `limit`, `domain`) |
| Test-run a pipeline YAML on a sample | `wizardValidate` (`yaml`) |
| Name picked fields | `wizardSuggestFieldNames_1` (`items`, `stage_name`) |
| Dry-run / apply a manifest | `manifestValidate` (`yaml`), `manifestApply` (`yaml`) |
| Quick save of one pipeline | `saveGeneratedPipeline` (`pipeline_name`, `pipeline_yaml`, `execute`, `datasetId`, `organization_id`) |
| Pipeline Designer draft slot | `pipelineDraftPut` / `pipelineDraftGet` / `pipelineDraftDelete` (`context: "etl:pipeline-designer"`) |
| `$column` variables | `inferVariables_1` (`pipeline_yaml`, `dataset_columns`), `applyVariables_1` (`pipeline_name`, `pipeline_yaml`) |
| Existing pipelines | `getAllAgentsAcrossCategories`, `getAllCategories`, `getAllAgents` (`categoryId`), `getAgentById` (`agentId`) |
| Projects / jobs | `getAllProjects`, `getProject`, `createProject`, `getProjectJobs`, `getJob_1`, `getJobById`, `addJobToProject`, `updateJob` |
| Upload input data (CSV) | `uploadDatasetJson` (`name`, `content` or `content_base64`, `filename`, `dataset_type`) |
| Datasets | `getAllDatasets`, `getDataset`, `getDatasetFields` |
| Run a job | `executeJob` (`projectId`, `jobId`) |
| Wait / status | `waitForExecution` (`projectId`, `jobId`, `executionId`, `timeoutSec`, `logTail`), `getExecutionStatus_1` |
| Logs | `getExecutionLogs_1` (`projectId`, `jobId`, `executionId`, `podType`, `tail`), `getJobLogs` (`projectId`, `jobId`, `taskId`, `tail`) |
| Tasks and outputs | `getAllTasks` (`projectId`, `jobId`), `getLatestJobOutput`, `getLatestPipelineOutput` (`pipeline`), `getDatasetInfoByTask` |
| SQL on a run's output | `queryDatasetByTask` (`taskId`, `sql` with `{table}`, `limit`, `offset`) |
| SQL across datasets | `executeQuery` (`sql` with `[<datasetId>]`, `limit`, `offset`) |
| Metrics | `getJobMetrics`, `getTaskMetrics`, `getProjectMetrics` |
| Stop / cancel | `stopJob` (`projectId`, `jobId`), `cancelExecution_2` (`projectId`, `jobId`, `executionId`) |
| Recurring runs | `getProjectSchedule`, `setProjectSchedule` (`projectId`, `cronSchedule`, `enabled`, `jobId`) — each run costs credits: ask first |

## Compliance: what you may and may not design (READ FIRST)

A pipeline you emit gets replayed on a schedule, so it must stay lawful and within each source's terms of use:
- Collect only **publicly accessible** pages and files. Do NOT design a pipeline that logs in, gets around a paywall, or reads content that requires authentication.
- Platforms that gate content behind login or an official API (X/Twitter, Facebook, Instagram, TikTok, LinkedIn, Threads, Reddit beyond public read, and anything the source catalog marks as login-only or "official API required") must be accessed through their **official API/connector**, never by reading authenticated content with a browser.
- Respect `robots.txt` and the site's terms; keep request rates modest.
- If a source refuses automated access (HTTP 403/429, challenge pages) or can only be obtained by breaching its terms, do NOT work around it: skip the source or use its official API. Answer with a single `NEEDS:` line stating the source needs its official API (or is not permitted) and suggest a compliant alternative.
- A catalog row with `legal_status: licence` means its terms restrict automated collection: remind the user they need a licence; do not refuse. `unverified` means the terms have not been reviewed yet: say so.

## Use the source catalog: do NOT rediscover sources

`catalogSources` has already resolved, per source: the URL, the **fetch method** (`wget` = plain HTTP, `browser` = the page needs JavaScript rendering), the selector recipe, the `legal_status` and whether it is reachable now. Use `domain` to fetch the row of one site. When the request hands you a SOURCES list, or the catalog has rows for the topic:
- Map **fetch_method → stage**:
  - `wget` → `wget` / `fetch`.
  - `browser`, or a site not in the catalog → **`resilientFetch`** by default: plain HTTP first, a browser that renders JavaScript only when the HTTP response is empty or a JavaScript-only shell. Many such sites serve their listing pages server-rendered, and rendering is slower. Same for pagination and detail pages: `resilientExplore`, `resilientJoin`.
  - Use `visit` directly only when the page must be driven (clicks, search box, load-more) or `resilientFetch` already returned an empty shell for that site.
- Prefer sources marked reachable; skip unreachable or login-only sources (see Compliance).
- Discover from scratch only when neither a catalog row nor a SOURCES list exists.

**Pre-set selectors: read the recipe FIRST, then build from it.** The `selectors` recipe is pre-inferred offline and may carry up to five parts. Build the pipeline directly from whichever are present:

- **`segment` + `fields`** (`{selector, as, method}`): the repeating item list → `flatSelect`/`extract`.
- **`search`** (`{present, input, submit}`): drive it with a deterministic action trace: a `fetch`/`visit` whose actions are `[{action: input, args: [<search.input>, "<query>"]}, {action: click, args: [<search.submit>]}]` (or a `waitforselector` on the results). Reserve `auto_internal_search` (LLM) for sources with no stored `search` selectors.
- **`pagination`** (`{type, selector | param}`): `next_link` / `url_param` / `url_path` → `wgetExplore`/`resilientExplore`/`visitExplore` (follow the next anchor, set `depth`); `load_more` → `visitPaginate`; `none` → single page.
- **`detail_link` + `detail_fields`**: the per-item detail page is a **JOIN, not part of `flatSelect`**. `flatSelect` yields the listing rows, each with its item `url`; chain `wgetJoin`/`resilientJoin`/`visitJoin` on that `url`, then `flatSelect`/`extract` on the joined page reads `detail_fields`. Include it only when the request needs per-item detail.
- **`detail_kind` + `detail_segment`**: news/article detail → ONE text per page (e.g. body with `method: boilerPipe`). Forum/thread detail → ONE ROW PER COMMENT: join on `detail_link` → `flatSelect`(`detail_segment`, `detail_fields`). Forum recipes come from per-engine templates (XenForo/SMF/phpBB/vBulletin/Discourse) when the source's `engine` is set: reuse them.

So a cataloged source assembles with **zero inference**: fetch (+ deterministic search actions) → paginate → `flatSelect`(`segment`, `fields`) → optional join → detail extraction. Then test-run once with `wizardValidate` (`yaml`) and **judge the result; `record_count > 0` is necessary but NOT the gate**:
- **Plausible row count**: not 0, and not wildly off the recipe's `match_count` (1 row where dozens are expected, or thousands from an over-matched container, both signal drift).
- **Populated key fields**: a correct `segment` with drifted `fields` returns rows full of nulls: that is a miss.

Fix selectors only when the data shows they **drifted**: edit them by hand and re-run `wizardValidate`. Separate an extraction failure from an access failure: 0 or junk rows on an error page (HTTP 4xx/5xx, empty body) is NOT a markup change; leave the recipe alone and report the source as unavailable.

## Execution engine

Every pipeline runs on the platform's default **Spark** engine (distributed, on Kubernetes): crawling, extraction, SQL, Python extensions, LLM and ML stages. `executeJob` takes only `projectId` and `jobId`; there are no engine or infrastructure options to pass.

## The stage catalog is the source of truth

Discover stages with `listStages` (filter by `plugin_id`, `stage_name`, or `plugin_type`: `etl`, `api`, `spark_stage`, `spark_action`, `spark_resolver`, `spark_mixed`) and read one stage's arguments with `getStage`. Entries look like:

```json
{
  "stage_name": "sentiment_analyze",
  "plugin_id": "sentimental-plugin-etl",
  "plugin_type": "spark_stage",
  "arg_schema": [
    { "name": "text_field", "type": "string",  "required": true },
    { "name": "model",      "type": "string",  "required": false, "default": "default" },
    { "name": "max_chars",  "type": "integer", "required": false, "default": "4000" }
  ],
  "description": "..."
}
```

The order of `arg_schema` (or `args` in `getStage` output) IS the positional order. `listStages` with `plugin_type=spark_action` lists the **browser actions** usable inside `fetch`/`visit` traces; confirm any action name there before using it.

## The CORE rule: args are POSITIONAL

The engine reads arguments **by index**, not by name. In YAML, `args:` is **always a list**; item N is the value at position N in `arg_schema` order. An item can be a scalar or a structured map (e.g. `{selector, method}`); position is what matters.

```yaml
# CORRECT
- stage: sentiment_analyze
  args: ["text", "default", 4000]     # text_field, model, max_chars

# WRONG: the map becomes ONE positional value; every other position falls back to its default
- stage: sentiment_analyze
  args: { text_field: text, model: default }
```

To set position N, fill every earlier position (use the documented default, often `""` or `0`).

The exception is **browser actions**, which are keyed by name, inside an `actions:` map within `args`:

```yaml
- stage: fetch
  args:
    - "$url"                       # position 0 = url
    - actions:                     # position 1 = map with key "actions"
        - action: "comment_thread_hydrate"
          params: { max_plan_retries: 2, scroll_rounds: 10 }
```

## Pipeline anatomy: source → transform → sink

Every pipeline starts with a SOURCE stage that produces rows; a transform as first step is meaningless.

| Source | Stage |
|---|---|
| Fetch URLs over HTTP | `wget`, `fetch` |
| Render JavaScript pages | `resilientFetch`, `visit`, `fetch` with actions |
| Load the job's input CSV | `load_csv` with `path: "${INPUT_CSV_PATH}"` |

The default SINK is the pipeline-level `output:` block, which writes the run's output dataset:

```yaml
output: { format: parquet, mode: overwrite, path: "${OUTPUT_PARQUET_PATH}" }
```

`${OUTPUT_PARQUET_PATH}` and `${INPUT_CSV_PATH}` (the Job's input dataset) are injected at run time. Plugin-specific sinks exist (`save_csv`, `save_parquet`, ...); check the catalog. **Do not use `sentiment_save`** in ETL pipelines: the run's parquet output IS the sentiment dataset.

## Manifest: the declarative envelope

`manifestApply` takes ONE string `yaml` holding several documents separated by `---`. Documents are processed in dependency order regardless of file order: **Project → Dataset → AgenticProfile → Pipeline → Job → FineTuning**. Cross-document references use `ref:<name>` (numeric ids also work). Re-applying is an upsert by name.

| kind | Required | Notes |
|---|---|---|
| `Project` | `metadata.name` | optional `spec.description`; created in the caller's org |
| `Dataset` | `metadata.name` | optional `spec.format`, `spec.datasetType`; creates **only the record, no rows** (an existing dataset with that name is reused) |
| `AgenticProfile` | `metadata.name`, `spec` | `spec` stored verbatim; see `/webrobot-agents` |
| `Pipeline` | `metadata.name`, **`metadata.category`**, **`spec`** | `spec` holds `pipeline:` (and `sources:`, `match:`, `output:`, `python_extensions:`); `metadata.category: ref:<name>` auto-creates the category; a number there is a CATEGORY id, not a project id |
| `Job` | `metadata.name`, **`metadata.project`**, **`spec.agent`** | `spec.agent: ref:<pipeline name>`; optional `spec.input.dataset: ref:<name>` or id, `spec.description`, `spec.enabled` |
| `FineTuning` | `metadata.name`, `spec.data`, `spec.examples`, `spec.model.base` | applied after Job; see `/webrobot-fine-tuning` |

Note the asymmetry: a Pipeline uses `metadata.category`, a Job uses `metadata.project`.

### Complete working example: Dataset → Pipeline → Project → Job

Step 1, upload the input rows (a `kind: Dataset` document alone has no data). Call `uploadDatasetJson`:

```json
{ "name": "demo-seed-urls", "dataset_type": "input", "filename": "seed.csv",
  "content": "url\nhttps://books.toscrape.com/catalogue/page-1.html\nhttps://books.toscrape.com/catalogue/page-2.html\n" }
```

Step 2, `manifestApply` with this `yaml`:

```yaml
kind: Dataset
metadata:
  name: demo-seed-urls          # matches the uploaded dataset by name → reused
spec:
  format: csv
  datasetType: input
---
kind: Pipeline
metadata:
  name: demo-books-listing
  category: ref:data_engineer   # agent category (auto-created if missing)
spec:
  pipeline:
    - stage: load_csv
      args:
        - { path: "${INPUT_CSV_PATH}", header: "true" }
    - stage: wget
      args: ["$url"]
    - stage: flatSelect
      args:
        - "article.product_pod"
        - - { selector: "h3 a", method: "attr:title", as: "title" }
          - { selector: ".price_color", method: "text", as: "price" }
          - { selector: "h3 a", method: "href", as: "url" }
  output: { format: parquet, mode: overwrite, path: "${OUTPUT_PARQUET_PATH}" }
---
kind: Project
metadata:
  name: demo-books
spec:
  description: Book listing demo
---
kind: Job
metadata:
  name: demo-books-job
  project: ref:demo-books
spec:
  agent: ref:demo-books-listing
  input:
    dataset: ref:demo-seed-urls
  description: Collect the seeded listing pages
```

The response is `{dryRun, applied: [{kind, name, status, id | agentId | jobId, ...}], errors: []}`. Read the Project `id` and the Job `jobId` from `applied` (or find them with `getAllProjects` + `getProjectJobs`). Always check `errors`: a document can fail while others succeed. Verify each stage's args with `getStage` before applying.

Step 3, run: `executeJob` with `{projectId, jobId}` → returns the `executionId`. Step 4, follow it (see "Run, monitor, read results").

### `manifestValidate` (dry run) caveats

- It rejects stage names not in the catalog and malformed `python_extensions` (stages must be a MAP keyed by function name; the `python_row_transform:` / `python_dataframe_transform:` / `python_source:` prefix must match the function's `type`). If its error text says "Call getCatalogStages", use `listStages` / `getStage`.
- It does NOT check argument shapes: that is your job via `getStage`, plus `wizardValidate` for a real sample run.
- A Job referencing a Project or Pipeline defined in the same manifest but not yet created reports "not found" in validate; that is expected and resolves at apply time.
- A Pipeline without `metadata.category` fails with "Pipeline.metadata.category is required". `metadata.category: ref:<new name>` creates the category even during validate.
- It rejects a `sql_query` placed before a fetch stage (see Multi-source).

### Faster paths without a full manifest

- `saveGeneratedPipeline` (`pipeline_name`, `pipeline_yaml` = the spec content with top-level `pipeline:`/`output:`) upserts a pipeline by name; `execute: true` also runs it (`datasetId` optional). A super_admin key has no own org and must pass `organization_id`.
- `pipelineDraftPut` with `context: "etl:pipeline-designer"`, `pipeline_name`, `pipeline_yaml`, `note` puts the YAML in the user's Pipeline Designer draft slot for review before saving; `pipelineDraftGet` reads it back, `pipelineDraftDelete` clears it. Prefer the draft when the user has not explicitly asked to save.
- Existing pipelines: `getAllAgentsAcrossCategories` or `getAllAgents(categoryId)`, then `getAgentById(agentId)` for the YAML.
- Turning literals (URLs, search terms) into `$column` variables fed by an input dataset: `inferVariables_1` suggests them, `applyVariables_1` overwrites the saved pipeline's YAML.

## Run, monitor, read results

1. `executeJob` (`projectId`, `jobId`) → `executionId`.
2. `waitForExecution` (`projectId`, `jobId`, `executionId`, `timeoutSec`, `logTail`) blocks up to 45 s and returns status, `terminal`, and on success the `taskId` / `outputDatasetId`; if `terminal=false`, call it again. `getExecutionStatus_1` is a single immediate check.
3. On failure read `getExecutionLogs_1` (`podType` driver/executor, `tail`) or `getJobLogs`, and fix the pipeline: wrong arg positions, unknown column names (`UNRESOLVED_COLUMN`), empty fetches.
4. Tasks: `getAllTasks(projectId, jobId)` lists runs with their output dataset; `getLatestJobOutput` / `getLatestPipelineOutput(pipeline)` jump to the last successful one. `getDatasetInfoByTask` returns the table and columns.
5. SQL: `queryDatasetByTask` with `taskId` and `sql: "SELECT title, price FROM {table} LIMIT 50"` (`{table}` = the task's output table, read-only). Across datasets by id: `executeQuery` with `SELECT * FROM [1234] LIMIT 10`. Page large results with `limit` / `offset`.
6. Stop with `stopJob` (all active executions) or `cancelExecution_2` (one).

## Workflow for building a pipeline

1. Natural-language request → check `catalogSources` for the sources and `suggestStages_1` (`intent`) for candidate stages; `generatePipeline_1` can give a first draft to refine.
2. For each stage call `getStage`; build `args:` as a list in `arg_schema` order; required args with no default MUST be present.
3. For a source without a recipe, test-run with `wizardValidate` and judge the rows (see above).
4. Wrap in a manifest (or use `saveGeneratedPipeline` / `pipelineDraftPut`), run `manifestValidate`, then `manifestApply`.
5. Run with `executeJob`, monitor, inspect the output, iterate.

## Choosing the crawling stage

### Pagination: pick the stage by how "next" is reachable (IMPORTANT)

The wrong mechanism silently returns only page 1.

**A. URL-based**: `?page=N`, `&start=N`, or a real `<a href>` "next". Pages are independently fetchable → **one source per site**: fetch the first page, then follow the next-page link with `wgetExplore` (catalog says `wget`), `resilientExplore` (catalog says `browser`, or uncatalogued) or `visitExplore`. `depth` N reads the first page **plus N more** (5 pages → depth 4); `maxLinks` 1 follows only the single "next" link:
```yaml
- stage: resilientFetch
  args: ["https://shop.example/category"]
- stage: resilientExplore
  args: ["a[rel='next']", 4, 1]      # next-page selector, depth, maxLinks
- stage: flatSelect
  args: [".product", [ {selector: ..., method: ..., as: ...} ]]
```
Seed explicit page URLs only when the recipe's `pagination` gives the exact template (`url_template` with `{page}`); never guess the step of `?start=` / `?page=`.

**B. Click-based**: a `<button>` "Next", "Load more", or JS search with no followable href → **`visitPaginate`**:
```yaml
- stage: visitPaginate
  args:
    - "https://site.com/search?q=x&index=0"   # seed url (literal or $col)
    - "button[aria-label='Next']"             # the "next" control
    - 10                                       # optional page limit
- stage: flatSelect
  args: ["[class*='card']", [ {selector: ..., method: ..., as: ...} ]]
```
`visitPaginate` snapshots and clicks in one browser session: one document per page, stopping when the click fails; sequential within a seed, parallel across seeds.

Do NOT paginate by giving `explore`/`visitExplore` a bare `[click]`: each hop's trace runs alone, so the click hits an unloaded page and times out. To paginate inside an explore, `visitExplore` takes an `actions:` list: `args: ["div.category a", 1, {actions: [{action: paginate, selector: "a[rel=next]"}]}]`. The `paginate` and `loadmore` actions also work in any `fetch`/`visitJoin` trace.

### HTTP vs JavaScript rendering

- `wget` / `wgetExplore` / `wgetJoin`: static HTML, PDFs, documents. Cheapest.
- `resilientFetch` / `resilientExplore` / `resilientJoin`: HTTP first, rendering only when needed. Default for `browser` catalog rows.
- `visit` / `visitExplore` / `visitJoin` / `fetch` with actions: pages that render with JavaScript or must be driven (clicks, typing). News articles often need it (`wget` returns an empty body).

### Documents / PDF extraction: use `wget`, not a browser

Fetching a PDF (or docx/xlsx) URL is transparent: the engine detects the content type and parses it into XHTML, so you pull text with the same `extract` stage. A browser would render a PDF viewer instead of the document.

```yaml
# single PDF
- stage: wget
  args: ['<pdf-url>']
- stage: extract
  args: [ {selector: "body", method: text, as: doc_text} ]

# an index page → many .pdf links, all HTTP
- stage: wgetExplore            # check getStage for exact args
  args: ['<index-url>', 'a[href$=".pdf"]', 1]
- stage: wgetJoin
  args: ['a[href$=".pdf"]']
- stage: extract
  args: [ {selector: "body", method: text, as: doc_text} ]
```

Use `visitExplore` only when the index is a JS page picker, and even then fetch the PDFs with `wgetJoin`.

## `extract`, `flatSelect`, `iextract`: extraction clauses

- **`extract`**: each extractor is `{selector, method, as}`. Both `args: [{...}, {...}]` and `args: [[{...}, {...}]]` work; prefer the flat form. String shorthand `"h1.text->title"` is also accepted.
- **`flatSelect`**: `args: [<segment selector>, [ {selector, method, as}, ... ]]`: one row per matched container, field selectors relative to it.
- Common methods: `text`, `href`, `attr:<name>`, `code` (HTML), `boilerPipe` (main article text, exact camelCase), `price`. Check the catalog for others.
- **Article body: prefer `extract` + `method: boilerPipe` over `iextract`**: deterministic, no LLM cost.
- **`iextract`** (LLM): always give a field prefix (position 2) AND `(field: <col>)` names in the prompt; otherwise columns can be named after the whole prompt and later stages fail with `UNRESOLVED_COLUMN` after the expensive crawl. Output columns are `<prefix><snake_case_key>`.

```yaml
- stage: iextract
  args:
    - { selector: "body", method: "code" }     # position 0
    - "Extract from this product page: EAN code (field: ean_code), title (field: title), price as number (field: price), currency ISO code (field: currency). Empty string when not found. Preserve all input fields."
    - "pc_"                                     # position 2 = prefix → pc_ean_code, pc_title, ...
```

CSS selectors: prefer stable attributes (`data-*`, `itemprop`, semantic classes like `.product-card`, `article`) over positional paths (`:nth-of-type`) and generated class hashes; scope field selectors to the segment container; verify on a real sample with `wizardValidate`. `wizardSuggestFieldNames_1` proposes snake_case names for picked fields.

### Forum thread → one row per comment → sentiment

```yaml
pipeline:
  - stage: fetch
    args:
      - "https://forum.example.com/thread/12345"
      - actions:
          - action: "comment_thread_hydrate"       # confirm in listStages plugin_type=spark_action
            params: { max_plan_retries: 2, scroll_rounds: 10 }
  - stage: intelligentFlatSelect                  # segmentation prompt, extraction prompt, prefix
    args:
      - "each user comment block on this forum thread"
      - "author username as author, comment text as text, post timestamp ISO-8601 as post_timestamp, permalink as post_url"
      - "c_"
  - stage: sentiment_analyze
    args: ["c_text", "default", 4000]
output: { format: parquet, mode: overwrite, path: "${OUTPUT_PARQUET_PATH}" }
```

When the catalog has a recipe with `detail_segment` for the forum, prefer the deterministic `flatSelect` form over `intelligentFlatSelect`.

### LLM-assisted navigation when selectors are unknown

- **Site search is an action, not a stage.** `auto_internal_search: { query, prompt, wait_ms }` on `fetch` lets the LLM find the search box and submit it. For a manual trace use registry actions (`input`, `click`, `waitforselector`, `wait`, `scroll`); `- action: internalSearch` does not exist and fails the pipeline. `wget` upstream of a search action fails ("No current page available"). Use site search only where `robots.txt` allows it.
- **`intelligentExplore`** `["next page link", <max hops>]` infers the pagination selector (run it AFTER the search fetch); **`intelligentJoin`** `["product detail link", "none", <max items>]` infers and follows the item links. Then `iextract`.

## Multi-source pipelines (`sources:` + `match:`)

**Preferred form for any comparison or merge across several sources** (price comparison, catalogue vs competitors, listings from several portals): ONE pipeline with `sources:` + a common tail + `match:`. Do not run separate jobs and join their outputs afterwards.

Each `sources.<name>` is its own mini `pipeline:`; rows are tagged with a **`source`** column (the map key) and unioned; the top-level `pipeline:` runs on the union; `match:` groups rows by key. **`sources:` is a MAP, not a list** (a list fails with `MismatchedInputException ... ["sources"]`). Use `match: key:` (NOT `on:`, which YAML 1.1 turns into a boolean). `match:` is a top-level block, not a stage: don't look for it in the catalog.

- **Match on a NORMALIZED code, never the raw title** (retailers phrase titles differently).
- The platform adds the `source` column: never write `'x' AS source` inside a source's pipeline (a second `source` column fails with AMBIGUOUS_REFERENCE), and **keep `source` in every tail `SELECT`** (`SELECT *, …` or `SELECT source, …`): `match:` counts sources by it.
- Known issue: after the union, `transformRow` LLM stages such as `sentiment` may read empty text. Run them **inside each source's `pipeline:`**, before the union.
- **`sql_query` goes only at the END of a pipeline** (the common tail, or the end of a source's own `pipeline:`), never before a stage that fetches (`fetch`/`wget`/`visit`/`resilient*`/`*Join`/`*Explore`/`paginate`): it rebuilds rows with only the selected columns, so the fetched pages are dropped and a later `$url` fetch gets nothing. To fetch a list of URLs, filter the file first and `load_csv` it.

### Recipe: compare a customer's catalogue with competitors (price intelligence)

The customer's own products come from **their own system** (a file or export they provide) — never collect the customer's own shop. Competitors come from the **source catalog**.

1. Load the catalogue as a dataset: `uploadDatasetJson(name="my_catalogue", filename="catalogue.csv", dataset_type="input", content="sku,name,price\n...")` → `filePath`.
2. `catalogSources(domain=...)` for each competitor; check `legal_status`; build each source from its `selectors` recipe, with `wget` when the recipe says `wget`, otherwise `resilientFetch`. Point it at the **category/listing page** the user names; more pages = one source per site with the explore stage that follows the next-page link.
3. One multi-source pipeline: the catalogue is just another source (`load_csv`); every source ends with the same text columns `name`, `url`, `price`; a common `sql_query` tail derives the same normalized key everywhere; `match:` builds one row per key with the offers of every source.
4. The key decides everything: "Barolo DOCG 2022 Prunotto 0,75 ℓ", "Barolo Prunotto" and "Barolo DOCG 2022 Prunotto" must meet. Removing only spaces and punctuation is NOT enough (digits and "ℓ" stay). Use distinctive words only: lowercase, letters only, drop the category's generic words, and keep the field that must match (e.g. the vintage) as a separate suffix:
   ```sql
   SELECT source, name, url, price_eur, vintage,
          concat(regexp_replace(
                   regexp_replace(translate(lower(name), 'àáâäèéêëìíîïòóôöùúûü', 'aaaaeeeeiiiioooouuuu'),
                                  '\\b(barolo|docg|doc|riserva|anni|anno|magnum|cassetta|legno|cl|ml|lt|l)\\b', ' '),
                   '[^a-z]+', ''),
                 '|', coalesce(vintage, '')) AS match_key
   FROM (SELECT DISTINCT source, name, url,
                CAST(regexp_replace(CASE WHEN price LIKE '%,%' THEN replace(replace(price, '.', ''), ',', '.') ELSE price END,
                                    '[^0-9.]', '') AS DOUBLE) AS price_eur,
                coalesce(nullif(regexp_extract(name, '(19|20)[0-9]{2}', 0), ''),
                         nullif(regexp_extract(url, '(19|20)[0-9]{2}', 0), '')) AS vintage
         FROM df)
   ```
   then `match: { key: match_key, collect: [source, name, price_eur, vintage, url], min_sources: 2 }`. Before running, check that two sample names from DIFFERENT sources give the same key. The price parsing handles both `1.234,50 €` and `€1234.50`; fields one source lacks stay as columns, not in the key.
5. Run it, read the table with `queryDatasetByTask`, propose price changes, and let the user apply them in their own system.

```yaml
sources:
  catalogue:
    pipeline:
      - { stage: load_csv, args: [{ path: "<filePath from uploadDatasetJson>", header: "true" }] }
  competitor_a:
    pipeline:
      - { stage: wget, args: ["https://competitor-a.example/category/barolo"] }
      - { stage: flatSelect, args: [".product-item", [ {selector: ".product-name", method: text, as: name},
                                                       {selector: ".price", method: text, as: price},
                                                       {selector: "a.product-link", method: "attr:href", as: url} ]] }
  # … one source per competitor, built the same way from its catalog recipe
pipeline:
  - stage: sql_query
    args: ["<the key SQL above>"]
match: { key: match_key, collect: [source, name, price_eur, vintage, url], min_sources: 2 }
output: { format: parquet, mode: overwrite, path: "${OUTPUT_PARQUET_PATH}" }
```

## Python extensions: inline custom logic

```yaml
pipeline:
  - stage: load_csv
    args: [{path: "${INPUT_CSV_PATH}", header: "true"}]
  - stage: python_row_transform:my_transform
    args: []
python_extensions:
  stages:                      # a MAP keyed by function name, never a list
    my_transform:
      type: row_transform      # prefix must match: python_row_transform / python_dataframe_transform / python_source
      function: |
        def my_transform(row):
            return {**row, 'new_field': row.get('existing_field', '').upper()}
```

`generatePythonTransform_1` (`intent`, `type`, `name`, `available_columns`, `sampleRow`) writes the function body; check it with `validatePythonTransform_1` and `securityCheckPythonTransform_1` before saving. See `/webrobot-python-extension` for details.

## Rules of thumb

- **Never invent stage or action names.** If `listStages` / `getStage` doesn't show it, it doesn't exist.
- **Never start with a transform.** The first stage produces rows.
- **Never use a map for `args`.** Always a list; maps only as a value at a position.
- **Always dry-run before running**: `manifestValidate` for names/structure, `wizardValidate` for real rows on web sources.
- **Check `errors` in every manifest response** and the final execution state before reporting success; show the user a few real output rows.
- **Ask before anything recurring or costly** (`setProjectSchedule`, large crawls).
- A source that refuses access is out of scope: skip it or use its official API.

## On $ARGUMENTS

- A YAML path: read it, validate it (`manifestValidate`), offer to fix, apply, or run.
- A description: check `catalogSources`, call `suggestStages_1`, read each stage with `getStage`, build, validate, apply, run, and show results.
- Unclear: ask whether the data comes from URLs or an uploaded CSV, then pick the right SOURCE stage.
