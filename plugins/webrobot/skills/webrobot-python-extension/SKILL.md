---
name: "webrobot-python-extension"
description: "Write, check and embed inline Python transforms (python_extensions) in WebRobot pipelines: generate the function with generatePythonTransform_1, check it with validatePythonTransform_1 and securityCheckPythonTransform_1, then validate and apply the Pipeline manifest. Use when the user wants custom row-level logic in a pipeline."
argument-hint: "[description of the transform logic, or a pipeline YAML path]"
user-invocable: true
---

# WebRobot Python Extensions

A Python extension is a function written inline in a pipeline, under `python_extensions`, and referenced as a stage
(`python_row_transform:<name>`). The engine runs it at execution time: on Spark as a UDF, on the `analytics` / `hybrid`
engines directly over the in-memory frame. Authoring is the same on every engine; only `dataframe_transform` depends on
the engine (Spark DataFrame API vs Polars).

Use it for logic that is specific to one pipeline, generated at design time, or changes often. Python extensions
have no database, LLM or storage access: they only see the rows.

## Tools (on the `webrobot` MCP server)

| Tool | Params | Does |
|------|--------|------|
| `generatePythonTransform_1` | `intent`, `type`, `name`, `available_columns`, `sampleRow` | Writes the function body from a natural-language intent. Saves nothing |
| `validatePythonTransform_1` | `functionBody` or `code` | Static check against the transform contract (syntax, function shape). Runs nothing |
| `securityCheckPythonTransform_1` | `functionBody` or `code` | Security review (file, network, system access). Saves nothing |
| `listStages_1` / `getStage` | `search` / `name` | Check that the extension name does not collide with a catalog stage |
| `getDatasetFields` / `getAgent` | `datasetId` / `categoryId`, `agentId` | Find the columns available to the transform |
| `manifestValidate` / `manifestApply` | `yaml` | Dry-run, then create or update the Pipeline |
| `pipelineDraftPut` | `context`, `pipeline_name`, `pipeline_yaml`, `note` | Propose the pipeline to the user's designer instead of saving it |

## Function contract

The function receives one row (a `dict`) and returns a dict with **all original fields plus the new ones**.

```python
def my_transform(row):
    value = row.get('some_field', '')
    return {**row, 'new_field': value.upper()}
```

- The key under `python_extensions.stages` must equal the `def` name.
- Standard library only (`re`, `json`, `math`, ...); no file, network or system access, no `exec`, no dunder tricks.
- Do not raise: return a default value instead.

## Types

| `type` | Stage reference | Use |
|--------|-----------------|-----|
| `row_transform` | `python_row_transform:<name>` | Parse, normalize, score, enrich one row (most common) |
| `dataframe_transform` | `python_dataframe_transform:<name>` | Whole-frame logic (engine-specific API) |
| `source` | `python_source:<name>` | Produce rows as a pipeline source |

The stage prefix must match the function's `type`, and `stages` must be a **map** keyed by function name, never a list.

## Pipeline manifest with an inline transform

```yaml
kind: Pipeline
metadata:
  name: products-clean
  category: ref:data_engineer
spec:
  pipeline:
    - stage: load_csv
      args: [{ path: "${INPUT_CSV_PATH}", header: "true" }]
    - stage: python_row_transform:parse_price
      args: []
  python_extensions:
    stages:
      parse_price:
        type: row_transform
        function: |
          def parse_price(row):
              import re
              s = str(row.get('raw_price', '')).replace(',', '.')
              m = re.search(r'(\d+(?:\.\d+)?)', s)
              return {**row, 'price': float(m.group(1)) if m else None}
```

For the rest of the Pipeline document (sources, output, Job) see `/webrobot-pipeline`.

## Workflow

1. Find the input columns: the preceding stages of the pipeline, `getDatasetFields` for a dataset, or `getAgent`
   for a saved pipeline.
2. Pick a unique name; check it with `listStages_1` (`search`) or `getStage`.
3. Write the function, or call `generatePythonTransform_1` with `intent`, `type: row_transform`, `name`,
   `available_columns` and a `sampleRow`.
4. Run `validatePythonTransform_1` and `securityCheckPythonTransform_1` on the code; fix every finding.
5. Embed it under `spec.python_extensions.stages` and reference it in `spec.pipeline`.
6. `manifestValidate`; fix the errors (unknown stage, malformed `python_extensions`, prefix/type mismatch).
7. Ask the user before `manifestApply`, or propose the pipeline with `pipelineDraftPut` if they only want a draft.

## Common patterns

```python
def add_discount_pct(row):
    original = row.get('original_price') or 0
    current = row.get('current_price') or 0
    pct = round((original - current) / original * 100, 2) if original > 0 else 0.0
    return {**row, 'discount_pct': pct}

def normalize_category(row):
    parts = [p.strip().title() for p in str(row.get('category', 'Other')).split(' > ') if p.strip()]
    return {**row, 'main_category': parts[0] if parts else 'Other',
            'sub_category': parts[1] if len(parts) > 1 else None}

def enrich_availability(row):
    raw = str(row.get('availability_text', '')).lower()
    status = 'in_stock' if 'stock' in raw else 'out_of_stock' if 'out' in raw else 'unknown'
    return {**row, 'availability': status}
```
