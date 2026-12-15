---
name: "webrobot-datasets"
description: "Work with WebRobot datasets: list and inspect them, upload a CSV with uploadDatasetJson, read columns, run read-only SQL with executeQuery (the [datasetId] shortcut) or queryDatasetByTask (the {table} placeholder), find the output dataset of a job run, and page results. Use when the user wants to upload data, look at a dataset, query results, or find what a job produced."
argument-hint: "[dataset task, e.g. \"upload sales.csv and sum by region\" or \"show the output of job 812\"]"
user-invocable: true
---

# WebRobot datasets

Connection and the tool map are in the `webrobot-setup` skill. Everything is scoped to the key's organization: other organizations' datasets answer 404, or 403 for SQL. A viewer key is read-only, and developer/viewer keys see only the datasets of projects they are assigned to.

## Model

- **INPUT** datasets are files you upload. **OUTPUT** datasets are written by job runs.
- SQL runs on Trino, where each dataset is a table.
- Every task of a job run points at its output dataset (`task.outputDatasetId`). A run's output is named `Job Output - <job name> - <yyyy-MM-dd HH:mm:ss>`.

## List and inspect

| Task | Tool |
|---|---|
| List (filters: `type` INPUT/OUTPUT, `format` CSV/JSON/PARQUET, `indexed`, `q`, paging) | `getAllDatasets` |
| One dataset | `getDataset` (`datasetId`) |
| Columns | `getDatasetFields` (`datasetId`) |
| Delete (ask the user first) | `deleteDataset` (`datasetId`) |

`getDatasetFields` returns `[{id,name,type,nullable,description}]`; for a CSV not yet catalogued it reads the header. **Use these exact names in SQL**: don't guess them.

## Upload a CSV

```
uploadDatasetJson(name="sales_2024", filename="sales.csv", dataset_type="input",
                  content="region,month,revenue_eur\nNorth,2024-01,1200\nSouth,2024-01,980\n")
→ {datasetId, name, organizationId, storagePath, filePath}
```

For large or non-UTF-8 files pass `content_base64` instead of `content`. The dataset can then be the input of a Job (`spec.input.dataset: <datasetId>`, see `webrobot-pipeline`).

## SQL

Both query tools accept **one read-only `SELECT` or `WITH` statement**. Rejected:

- `;`, `--` or `/* */` comments
- double-quoted or back-quoted identifiers (`"Col Name"` → 403)
- comma joins (`FROM a, b`): use `JOIN`
- `information_schema` / system schemas
- tables of other organizations

Write column names unquoted, exactly as `getDatasetFields` returns them. Response: `{success, columns:[...], data:[{col:val,...}], rowCount, executionTimeMs, error}`.

**Limits.** `limit` defaults to 1000 rows and is appended as `LIMIT n` only when your SQL has no `limit`. To page, write it in the SQL with a stable order: `... ORDER BY id OFFSET 2000 LIMIT 1000`. Don't use the `offset` parameter (it is appended after the LIMIT).

### `executeQuery`: any of your datasets, by id

`executeQuery(sql, limit)`. Write `[<datasetId>]` where the table goes; the server swaps it for the dataset's table after checking that it belongs to your organization. Several datasets can be joined:

```sql
SELECT region, SUM(revenue_eur) AS revenue FROM [1234] GROUP BY region ORDER BY revenue DESC
SELECT o.sku, o.price, c.price AS competitor FROM [1234] o JOIN [1250] c ON o.sku = c.sku
```

Don't pass `catalog` or `schema`. `getTableColumns` / `listTables` need real table names; prefer `[id]` plus `getDatasetFields`. On a job's parquet output `executeQuery` can fail with `Catalog 'null'`: use `queryDatasetByTask` for job outputs.

### `queryDatasetByTask`: the output of one run

`queryDatasetByTask(taskId, sql="SELECT ... FROM {table} ...", limit)`. `{table}` (or `${table}`) becomes the task's output table; only that table may be read, CTEs over it are allowed. An empty `sql` selects all columns. If the output isn't indexed yet it is indexed first; 412 `NOT_INDEXED` means that failed.

Response: `{taskId, datasetId, datasetName, tableName, query:{success,columns,data,rowCount,...}}`.

`getDatasetInfoByTask(taskId)` gives the output dataset id, name, `indexed`, `fullTableName` and `columns`. The reverse lookup is `getTaskByOutputDataset(datasetId)`.

## Find the output dataset of a job run

1. You have `projectId`, `jobId` and the `executionId` from `executeJob`.
2. Call `waitForExecution` (`projectId`, `jobId`, `executionId`). Each call waits at most 45 s and returns `{executionId, status, statusString, terminal}`; repeat until `terminal` is true. On success it also carries **`taskId` and `outputDatasetId`**; on failure, `logTail`.
3. Query it with `queryDatasetByTask(taskId, sql="... FROM {table} ...")`.

Fallback: `getAllTasks` (`projectId`, `jobId`) lists the tasks; the run's task is the one whose `executionReferenceId` equals the `executionId` (don't just take the latest task). Without a task: `getAllDatasets(type="OUTPUT")` and pick names starting with `Job Output - <job name> - `. `getLatestJobOutput(projectId, jobId)` returns the latest output of a job.

## Exporting rows

There is no file-download tool. Page through the rows with SQL (`ORDER BY ... OFFSET n LIMIT 1000`) and assemble the result, or download the dataset from the console.

## Worked examples

### 1. Upload a CSV and aggregate it

1. `getCurrentUser` to confirm the organization.
2. `uploadDatasetJson(name="sales_2024", content="region,month,revenue_eur\nNorth,2024-01,1200\nNorth,2024-02,1350\nSouth,2024-01,980\n")` → `datasetId: 1234`.
3. `getDatasetFields(datasetId="1234")` → `region, month, revenue_eur`.
4. `executeQuery(sql="SELECT region, SUM(revenue_eur) AS revenue, COUNT(*) AS months FROM [1234] GROUP BY region ORDER BY revenue DESC", limit=100)`.

### 2. Run a job and read what it produced

`executeJob(projectId, jobId)` → `waitForExecution` until `terminal` (gives `taskId`, `outputDatasetId`) → `getDatasetInfoByTask(taskId)` → `queryDatasetByTask(taskId, sql="SELECT * FROM {table} LIMIT 20")`.

### 3. Compare a run's output with an uploaded reference list

Scraped prices in output dataset 1301; reference catalog in uploaded dataset 1234 (`sku, list_price`):

```
executeQuery(sql="SELECT r.sku, r.list_price, o.price, o.price - r.list_price AS delta
                  FROM [1234] r JOIN [1301] o ON r.sku = o.sku
                  WHERE o.price < r.list_price ORDER BY delta LIMIT 200")
```

A task-scoped query can't join another table: use `executeQuery` with `[id]` shortcuts for joins.

## Errors

| Error | Meaning |
|---|---|
| 403 `only one plain SELECT statement…` | `;`, a comment, or a quoted identifier is in the SQL. |
| 403 `comma joins are not allowed` | Rewrite `FROM a, b` as `JOIN`. |
| 403 `only {table} may be read here` | `queryDatasetByTask` read another table. Use `executeQuery`. |
| 403 `Access denied to dataset [id]` / 404 | The dataset belongs to another organization, or to a project you're not assigned to. |
| 404 `Task … has no output dataset` | The run hasn't finished, or failed before writing. Check `getExecutionStatus_1` / `getExecutionLogs_1`. |
| 412 `NOT_INDEXED` | The output table could not be registered. Check that the run completed and wrote files. |
| 500 with Trino error text | SQL error, usually a wrong column name. Re-check with `getDatasetFields`. |
