#!/usr/bin/env python3
"""WebRobot MCP Server — auto-generated from the live OpenAPI spec.

Two deployment modes via env vars:

  MCP_TRANSPORT  stdio|http   default: stdio (local plugin)
                              http for online k8s deploy.
  MCP_SCOPE      full|demo    default: full (all 216 paths, requires auth).
                              demo = only /webrobot/api/demo/* (public, no auth).
  MCP_HOST       host         default: 0.0.0.0   (only used when transport=http)
  MCP_PORT       port         default: 8080      (only used when transport=http)
  MCP_PATH       path prefix  default: /mcp      (only used when transport=http)

Spec source: <WEBROBOT_API_ENDPOINT>/api/openapi.json, fetched at startup.

Auth (for MCP_SCOPE=full only):
  1. Env: WEBROBOT_API_ENDPOINT, WEBROBOT_API_KEY, WEBROBOT_JWT
  2. ~/.claude/plugins/webrobot/config.json
  3. ~/.config/webrobot/config.cfg | ~/.webrobot/config.cfg | ./config.cfg (HOCON-ish)
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import httpx
from httpx._content import ByteStream
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers
from fastmcp.server.openapi import MCPType, RouteMap
from starlette.requests import Request
from starlette.responses import JSONResponse

# ── Config loading ────────────────────────────────────────────────────────────


def _parse_hocon_credentials(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for key in ("api_endpoint", "apikey", "jwt", "bearer", "token"):
        m = re.search(rf'{key}\s*=\s*"([^"]*)"', text)
        if m:
            out[key] = m.group(1)
    return out


def _parse_json_credentials(text: str) -> dict[str, str]:
    try:
        data = json.loads(text)
    except Exception:
        return {}
    return {
        k: v
        for k, v in data.items()
        if k in ("api_endpoint", "apikey", "jwt", "bearer", "token")
        and isinstance(v, str)
        and v
    }


PLUGIN_CONFIG_DIR = Path.home() / ".claude" / "plugins" / "webrobot"
PLUGIN_CONFIG_FILE = PLUGIN_CONFIG_DIR / "config.json"


def _load_config() -> tuple[str, str, str]:
    """Returns (base_url, auth_header, source_label)."""
    endpoint = os.environ.get("WEBROBOT_API_ENDPOINT", "")
    api_key = os.environ.get("WEBROBOT_API_KEY", "")
    jwt = os.environ.get("WEBROBOT_JWT", "")
    source = "env" if (endpoint or api_key or jwt) else ""

    def _absorb(creds: dict[str, str], label: str) -> None:
        nonlocal endpoint, api_key, jwt, source
        endpoint = endpoint or creds.get("api_endpoint", "")
        api_key = api_key or creds.get("apikey", "")
        jwt = jwt or creds.get("jwt") or creds.get("bearer") or creds.get("token", "")
        if not source and (endpoint or api_key or jwt):
            source = label

    if not (endpoint and (api_key or jwt)) and PLUGIN_CONFIG_FILE.exists():
        _absorb(_parse_json_credentials(PLUGIN_CONFIG_FILE.read_text()), str(PLUGIN_CONFIG_FILE))

    if not (endpoint and (api_key or jwt)):
        for candidate in (
            Path.home() / ".config" / "webrobot" / "config.cfg",
            Path.home() / ".webrobot" / "config.cfg",
            Path("config.cfg"),
        ):
            if candidate.exists():
                _absorb(_parse_hocon_credentials(candidate.read_text()), str(candidate))
                if api_key or jwt:
                    break

    base_url = (endpoint or "https://api.webrobot.eu").rstrip("/")
    if jwt:
        auth = f"Bearer {jwt}"
    elif api_key:
        auth = f"ApiKey {api_key}"
    else:
        auth = ""
    return base_url, auth, source or "none"


# ── Server bootstrap ──────────────────────────────────────────────────────────


async def _forward_client_auth(request: httpx.Request) -> None:
    """Per-request PROXY hook: copy the END-USER's credential from the incoming
    MCP HTTP request onto the upstream API call. The MCP holds NO key of its own
    — authentication + per-org RBAC are entirely the REST API's job
    (UnifiedAuthFilter). Forwards both `Authorization: Bearer <jwt>` (platform
    OAuth) and `X-API-Key` (WebRobot key); whichever the client sent."""
    try:
        incoming = get_http_headers(include_all=True)
    except Exception:
        incoming = {}
    auth = incoming.get("authorization")
    api_key = incoming.get("x-api-key")
    if auth:
        request.headers["Authorization"] = auth
    if api_key:
        request.headers["X-API-Key"] = api_key


async def _unwrap_opaque_body(request: httpx.Request) -> None:
    """Per-request hook: togli l'involucro `{"body": {...}}` dal corpo JSON.

    Gli endpoint Jersey che leggono un `Map<String,Object>` grezzo hanno un
    requestBody OpenAPI senza proprieta' nominate. FastMCP lo modella come UN
    parametro libero chiamato `body` e poi, al momento di costruire la richiesta,
    lo serializza come una PROPRIETA' del corpo invece di usarne il valore COME
    corpo. L'API riceve quindi `{"body": {...}}` e non vede nessuno dei campi.

    Verificato sul campo contro `PUT /auth/organizations/{id}`:
        {"node_pool": "screebits"}            -> 200
        {"body": {"node_pool": "screebits"}}  -> 400 "No fields to update"

    Finora si aggirava endpoint per endpoint (escludi la rotta, registra un tool
    tipizzato). Funziona, ma copre solo quelli a cui qualcuno ha pensato: ogni
    nuovo endpoint con corpo non tipizzato nasce rotto, e il sintomo — campi che
    spariscono senza errore — non indica mai la causa.

    L'involucro si toglie solo quando l'oggetto ha ESATTAMENTE una chiave `body`
    con dentro un oggetto: cosi' un corpo che avesse legittimamente un campo
    chiamato `body` accanto ad altri resta intatto.
    """
    if request.method not in ("POST", "PUT", "PATCH"):
        return
    if "json" not in (request.headers.get("Content-Type") or ""):
        return
    try:
        raw = request.content
        if not raw:
            return
        payload = json.loads(raw)
    except Exception:
        return
    if not (isinstance(payload, dict) and list(payload.keys()) == ["body"]):
        return
    inner = payload["body"]
    if not isinstance(inner, (dict, list)):
        return
    new_body = json.dumps(inner).encode()
    # Servono TUTTI E TRE. Aggiornare solo `_content` e l'intestazione lascia httpx a spedire lo
    # stream originale mentre dichiara la lunghezza nuova: il risultato e' un
    # "Too much data for declared Content-Length" al posto della richiesta. Lo stream e' cio' che
    # viene davvero inviato.
    request.stream = ByteStream(new_body)
    request._content = new_body
    request.headers["Content-Length"] = str(len(new_body))


def _build_httpx_client(base_url: str, scope: str) -> httpx.AsyncClient:
    headers: dict[str, str] = {
        "Accept": "application/json",
        "User-Agent": "webrobot-mcp/2.0",
    }
    # full scope = PROXY: forward the caller's own credential per-request (no
    # baked-in key, so safe to expose publicly). demo scope = public endpoints,
    # no auth at all.
    # L'unwrap vale per entrambi gli scope: il difetto sta nel modo in cui FastMCP
    # costruisce il corpo, non nell'autenticazione.
    hooks = [_unwrap_opaque_body]
    if scope == "full":
        hooks.insert(0, _forward_client_auth)
    event_hooks = {"request": hooks}
    return httpx.AsyncClient(
        base_url=f"{base_url}/api",
        headers=headers,
        timeout=httpx.Timeout(60.0, connect=15.0),
        event_hooks=event_hooks,
    )


def _deopacify_spec(spec: dict) -> int:
    """Remove request-body OPACITY across the WHOLE spec.

    Jersey endpoints that read a raw `Map<String,Object>` emit a requestBody
    schema of `{type: object, additionalProperties: {type: object}}`. That
    constraint forces every body VALUE to itself be an object, so plain string
    fields (e.g. `yaml`, `csv`, `content`) get dropped before the request is
    sent — the API then sees an empty/invalid body ("Missing 'yaml' field").

    Relax every such opaque map to `additionalProperties: true` (any JSON value
    allowed) so free-form bodies pass through unchanged. One pass, all endpoints
    — no per-endpoint typed wrapper needed. Returns the count relaxed."""
    count = 0

    def walk(node):
        nonlocal count
        if isinstance(node, dict):
            ap = node.get("additionalProperties")
            # opaque map: additionalProperties is an object-typed schema with no
            # own properties (i.e. "any object") → allow any JSON value instead.
            if isinstance(ap, dict) and ap.get("type") == "object" and "properties" not in ap:
                node["additionalProperties"] = True
                count += 1
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(spec.get("paths", {}))
    walk(spec.get("components", {}))
    return count


def _fetch_spec(base_url: str) -> dict:
    spec_url = f"{base_url}/api/openapi.json"
    print(f"  → fetching OpenAPI spec from {spec_url}", file=sys.stderr)
    resp = httpx.get(spec_url, timeout=30.0)
    resp.raise_for_status()
    spec = resp.json()
    # WebRobot's Jersey OpenAPI emitter currently omits the required `info`
    # block (only "openapi" + "paths" + "components" come through). Pydantic
    # in fastmcp rejects the spec with a hard "missing field info" error.
    # Inject a synthetic block defensively so the MCP boots regardless of
    # what the server-side emitter chooses to include.
    if "info" not in spec or not isinstance(spec.get("info"), dict):
        spec["info"] = {
            "title": "WebRobot API",
            "version": str(spec.get("openapi", "1.0.0")),
            "description": "Auto-injected — Jersey emitter did not provide an info block.",
        }
        print("  ! `info` missing from spec — injected synthetic block", file=sys.stderr)
    relaxed = _deopacify_spec(spec)
    paths = len((spec.get("paths") or {}))
    print(f"  ✓ spec loaded ({paths} paths, de-opacified {relaxed} map bodies)", file=sys.stderr)
    return spec


# Demo POST endpoints whose Jersey handlers read a raw Map → their OpenAPI
# requestBody is an opaque generic object ({additionalProperties}), so the
# auto-generated tools don't tell the agent which fields to send. We EXCLUDE
# them from from_openapi and register explicit, typed replacements below.
_DEMO_OPAQUE_EXCLUDE = [
    r"^/webrobot/api/demo/generate-pipeline$",
    r"^/webrobot/api/demo/save-generated-pipeline$",
    r"^/webrobot/api/demo/wizard/validate$",
    r"^/webrobot/api/demo/execute/.*",
    r"^/webrobot/api/demo/wizard/cmf/open$",
    r"^/webrobot/api/demo/wizard/infer-selector$",
    r"^/webrobot/api/demo/wizard/infer-fields$",
    r"^/webrobot/api/demo/wizard/infer-segment$",
    r"^/webrobot/api/demo/wizard/infer-variables$",
    r"^/webrobot/api/demo/wizard/apply-variables$",
    # Multipart file upload: its Jersey signature is FormDataMultiPart, so the
    # auto-generated tool serializes the whole multipart object and the MCP
    # (JSON-RPC, no multipart boundary) hits HTTP 415. Excluded here; replaced
    # by the typed JSON `uploadDataset` tool below (create-dataset).
    r"^/webrobot/api/demo/upload-dataset/.*",
]


# Full-scope (authenticated main API) endpoints whose auto-generated tool is
# unusable, EXCLUDED and replaced by typed tools in _register_full_tools:
#  - upload-dataset/* : Jersey FormDataMultiPart -> multipart, MCP hits HTTP 415.
#  - datasets/upload-json : reads a raw Map<String,Object> -> opaque OpenAPI body
#    ({additionalProperties}), so the agent isn't told which fields to send.
_FULL_OPAQUE_EXCLUDE = [
    r"^/webrobot/api/demo/upload-dataset/.*",
    r"^/webrobot/api/datasets/upload-json$",
    # Manifest apply/validate read a raw Map<String,Object> {yaml:...}. FastMCP
    # models that as a single free-form `body` param and wraps it, so the API
    # never sees a top-level `yaml` ("Missing 'yaml' field"). De-opacifying the
    # spec isn't enough (the wrapper remains) — replaced by typed tools below.
    r"^/webrobot/api/manifest/apply$",
    r"^/webrobot/api/manifest/validate$",
    # Salvataggio pipeline del mirror tenant: il corpo E' tipizzato, ma lo schema pubblicato
    # NON e' quello del codice in esecuzione. Misurato il 26-09-2026: l'immagine dell'API mette
    # sul classpath una copia dei jar dei plugin ferma al 25-08, mentre i plugin veri arrivano da
    # MinIO; swagger scansiona la copia vecchia, quindi lo spec descrive l'API di un mese prima.
    # In concreto `organization_id` (assegnare la pipeline a un'altra organizzazione) esiste
    # nell'endpoint ma non nello spec, e FastMCP scarta i campi che lo schema non dichiara: la
    # chiamata partiva senza organizzazione e tornava 401. Con il corpo costruito qui sotto lo
    # strumento non dipende piu' da quanto lo spec sia aggiornato.
    r"^/webrobot/api/tenant/save-generated-pipeline$",
    # FineTuning (manifest kind): the generated names would be list_N/get_N/start_N/cancel_N, useless to an
    # agent. Replaced by fineTuningList/Status/Start/Cancel below.
    r"^/webrobot/api/fine-tuning(/.*)?$",
    # LLM gateway: the broker itself (/llm-broker/v1) takes a broker token, not this key, so as a tool it only
    # 401s; the management API gets typed tools (llmGateway*). POST /llm-gateway/token is left out on purpose:
    # it returns a secret that must not pass through the model's context (mint it in the console or with curl).
    r"^/webrobot/api/llm-broker(/.*)?$",
    r"^/webrobot/api/llm-gateway(/.*)?$",
    # Job execute reads a raw Map<String,Object> -> opaque OpenAPI body, so FastMCP
    # serializes it per the (empty) schema and DROPS unknown fields like `engine`
    # (the engine selector never reaches Jersey -> always Spark). Replaced by a typed
    # executeJob_1 tool below that explicitly carries `engine`.
    r"^/webrobot/api/projects/id/[^/]+/jobs/[^/]+/execute$",
    # Piani di fatturazione: creazione e aggiornamento perdevano in SILENZIO i campi non stringa.
    # Provato uno per uno su PUT /billing/plans/{id} il 18-08-2026: `description` (stringa) veniva
    # applicato, mentre `is_active` (boolean), `setup_amount` (number) e `etl_entitlements` (object)
    # non arrivavano affatto — Jersey li riceveva null e rispondeva 400 "No fields to update".
    #
    # Sulla POST, che non ha parametro di percorso, numeri e array passavano: si perdeva solo
    # `etl_entitlements`, il cui schema e' un oggetto OPACO ({"type":"object"} senza properties).
    # Il sospetto e' quindi che la traduzione dello schema sbagli quando un'operazione ha SIA un
    # parametro di percorso SIA un corpo tipizzato, ma non e' stato possibile osservarlo sul filo.
    #
    # Invece di indovinare il meccanismo, si segue la strada gia' usata sopra per gli altri casi
    # rotti: si esclude la rotta e si registra uno strumento tipizzato che costruisce il corpo da
    # se'. Non dipende da come FastMCP traduce lo schema, quindi non puo' ripetere quel difetto.
]

# Le due rotte dei piani si escludono SOLO in scrittura: le GET (catalogo standard e piani per
# organizzazione) funzionano benissimo e sono usate di continuo. Escluderle per ogni metodo, come
# fa l'elenco qui sopra, avrebbe tolto anche quelle.
_FULL_METHOD_SCOPED_EXCLUDE = [
    # getStage: the generated tool's path param is `name`, but agents call it with `stage_name` (the
    # name listStages uses). FastMCP drops the unknown arg and leaves `{name}` in the URL → 404
    # "Stage not found: {name}" on stages that exist (designer run 10-25, resilientExplore).
    # Replaced by a typed getStage accepting both.
    (r"^/webrobot/api/manifest/stages/[^/]+$", ["GET"]),
    (r"^/webrobot/api/billing/plans$", ["POST"]),
    (r"^/webrobot/api/billing/plans/[^/]+$", ["PUT"]),
]


def _route_maps_for_scope(scope: str) -> list[RouteMap]:
    """First match wins. EXCLUDE drops the operation entirely."""
    if scope == "demo":
        maps = [RouteMap(pattern=p, mcp_type=MCPType.EXCLUDE) for p in _DEMO_OPAQUE_EXCLUDE]
        maps += [
            RouteMap(pattern=r"^/webrobot/api/demo/.*", mcp_type=MCPType.TOOL),
            RouteMap(pattern=r".*", mcp_type=MCPType.EXCLUDE),
        ]
        return maps
    # full: keep everything as Tool (don't promote GETs to Resources — most
    # MCP clients today drive Tools well and Resources less so), minus the
    # opaque/multipart endpoints replaced by typed tools below.
    maps = [RouteMap(pattern=p, mcp_type=MCPType.EXCLUDE) for p in _FULL_OPAQUE_EXCLUDE]
    maps += [RouteMap(pattern=p, methods=m, mcp_type=MCPType.EXCLUDE)
             for p, m in _FULL_METHOD_SCOPED_EXCLUDE]
    # Architectural boundary: the PUBLIC demo studio (/webrobot/api/demo/*, demo-org,
    # capped, no-auth) must NOT leak into the AUTHENTICATED full MCP. Authenticated
    # agents use the org-scoped /tenant/* mirror (TenantStudioApiV10) — same studio
    # surface (generate/save/execute/wizard/rag/dataset/...), typed bodies, JWT org
    # scoping + plan limits. Exclude the whole demo surface so the agent sees only the
    # tenant + real APIs (kills the duplicate generatePipeline vs generatePipeline_1, etc.).
    maps += [RouteMap(pattern=r"^/webrobot/api/demo/.*", mcp_type=MCPType.EXCLUDE)]
    maps += [RouteMap(pattern=r".*", mcp_type=MCPType.TOOL)]
    return maps


def _register_full_tools(mcp: FastMCP, client) -> None:
    """Typed replacements for the opaque/multipart endpoints in FULL scope
    (authenticated main API). Field names match DatasetCrudApiV10.uploadDatasetJson."""
    async def _post(path: str, payload: dict):
        r = await client.post(path, json=payload)
        if r.status_code >= 400:
            return {"error": f"HTTP {r.status_code}", "detail": r.text[:600]}
        try:
            return r.json()
        except Exception:
            return {"raw": r.text[:1000]}

    async def _get(path: str, params: dict | None = None):
        r = await client.get(path, params=params or {})
        if r.status_code >= 400:
            return {"error": f"HTTP {r.status_code}", "detail": r.text[:600]}
        try:
            return r.json()
        except Exception:
            return {"raw": r.text[:1000]}

    @mcp.tool(name="catalogSources")
    async def catalog_sources(country: str | None = None, category: str | None = None,
                              topic: str | None = None, fetch: str | None = None,
                              ready: str | None = None, limit: int = 50,
                              include_selectors: bool = True, domain: str | None = None) -> dict:
        """Curated platform source catalog: which sources exist per country / category / topic and —
        crucially — HOW to fetch each one (fetch_method 'wget' = simple HTTP vs 'browser' = camoufox
        visit), its anti_bot posture, whether a residential proxy is needed, whether it is reachable
        now (ready), and the pre-inferred `selectors` RECIPE (segment / fields / search / pagination /
        detail_link / detail_fields). GET /webrobot/api/catalog/sources.

        `include_selectors` (default true) asks for the recipe; the platform returns it only to
        data-engineering callers (the `etl:create` scope), otherwise just the metadata. When a
        `selectors` recipe is present, BUILD the pipeline from it (do NOT rediscover): map
        fetch_method -> stage (wget -> wget/fetch, browser -> visit), drive `search` with a
        deterministic input/click, paginate per `pagination`, extract with `flatSelect` on
        segment/fields, and follow `detail_link` via wgetJoin/visitJoin for detail_fields.
        anti_bot='login' means the source needs its official API, not scraping. Ordered cheapest-first.

        `domain` (e.g. "farmae.it") returns the row(s) of ONE site — use it to find the recipe the
        auto-setup already validated before inducing selectors live. Each row has `legal_status`
        (ok | licence | unverified): "licence" means its terms restrict automated collection — remind
        the user they need a licence, do not refuse."""
        params = {k: v for k, v in {
            "country": country, "category": category, "topic": topic,
            "fetch": fetch, "ready": ready, "limit": limit, "domain": domain,
            "includeSelectors": "true" if include_selectors else None,
        }.items() if v is not None}
        return await _get("/webrobot/api/catalog/sources", params)

    @mcp.tool(name="uploadDatasetJson")
    async def upload_dataset_json(name: str, content: str | None = None,
                                  content_base64: str | None = None,
                                  filename: str = "dataset.csv",
                                  dataset_type: str = "input",
                                  organization_id: str | None = None) -> dict:
        """Upload a dataset to the authenticated main API via JSON (NOT multipart).
        Pass the CSV either as raw text in `content` (first line = header) or
        base64 in `content_base64` (use base64 for large/binary files). `dataset_type`
        is 'input' or 'output'. `organization_id` scopes the dataset to a concrete
        org — REQUIRED when calling as super_admin; ignored otherwise (taken from the
        auth context). Stored under the per-org MinIO prefix with a random dir.
        Returns {datasetId, name, organizationId, storagePath, filePath}.

        This is the real (non-demo, no size-cap) upload path; the demo create-dataset
        tool is size-capped and unscoped."""
        body: dict = {"name": name, "filename": filename, "datasetType": dataset_type}
        if content_base64:
            body["contentBase64"] = content_base64
        elif content is not None:
            body["content"] = content
        else:
            return {"error": "BAD_REQUEST", "detail": "pass `content` (CSV text) or `content_base64`"}
        if organization_id:
            body["organizationId"] = organization_id
        return await _post("/webrobot/api/datasets/upload-json", body)

    @mcp.tool(name="manifestApply")
    async def manifest_apply(yaml: str) -> dict:
        """Apply a multi-document WebRobot manifest (the declarative way to create
        Project / Pipeline / Job / Dataset / FineTuning). `yaml` is the full multi-doc YAML
        string (docs separated by `---`). Dependency-ordered tiers: Project (tier0)
        -> Dataset (tier1) -> Pipeline (tier2, metadata.project = category id, spec
        holds the pipeline stages + output) -> Job (tier3, spec.agent: ref:<name>,
        spec.input.dataset: <id|ref>) -> FineTuning (tier4). Cross-doc refs via `ref:<name>`.

        kind: FineTuning — a LoRA/QLoRA/full fine-tuning of an open-weight model on the data of a Job or
        dataset, run by the platform (never by Spark): examples -> training -> evaluation base vs adapter.
          metadata: {name: lowercase-name, organization_id: "N" (super_admin only)}
          spec:
            data:     {job: ref:<Job name> | <job id>, run: auto|always|never}  or  {dataset: <id>}
            examples: {prompt: "...{column}...", response: "{column}"  |  teacher: {model, instruction},
                       validation: 0.1, maxRows, system}
            model:    {base: Qwen/Qwen3-4B-Instruct-2507, method: lora|qlora|full, r: 16, alpha: 32, epochs: 3}
            compute:  {engine: runpod, gpu: "NVIDIA RTX A5000" or a list tried in order, hours: 0.5 (per stage),
                       credential: <RunPod credential id> — needed for BYOC subscriptions only; SaaS (credits)
                       organizations run on the platform account and pay in credits}
            evaluate: true
          MUSIC (model.type: music, base ACE-Music/Ace-Step1.5, MIT): the data needs the AUDIO FILE of each row in the
          org's storage (ETL stage downloadMedia -> media_path, media_status ok|exists; only public domain/CC0/CC BY):
            examples: {audio: media_path, caption: "...{column}..." (one caption per clip), clipSeconds: 60,
                       maxRows: 64, prompts: [3-6 captions for the listening test]}
            model:    {base: ACE-Music/Ace-Step1.5, type: music, method: lora, r: 64, epochs: 100, listenSeconds: 30}
            compute:  a 24 GB GPU ("NVIDIA GeForce RTX 4090", "NVIDIA RTX A5000", "NVIDIA GeForce RTX 3090"), hours 1-1.5
          evaluation = the same prompts and seeds generated by the base model and by the fine-tuned one, as MP3:
          fineTuningStatus -> metrics.evaluation.audio[{prompt, base, adapter, baseUrl, adapterUrl}] (links valid 1 h).
        apply only REGISTERS it and returns {id, ceilingUsd, payer, ceilingCredits (SaaS)}: confirm the spend
        with the person, then fineTuningStart(id).

        Returns {applied:[{kind,name,status,id...}], errors:[]}. Use manifestValidate
        first for a dry-run. POSTs {yaml} to /webrobot/api/manifest/apply."""
        return await _post("/webrobot/api/manifest/apply", {"yaml": yaml})

    # ── App Hosting ───────────────────────────────────────────────────────
    # Generic app hosting lives in the console server (it is not part of the Jersey
    # OpenAPI spec): these tools pass the call to its MCP endpoint with the CALLER's
    # own credential. The MCP holds no key, and what may be done is decided there:
    # never creating or deleting clusters, passwords, public ports or removals.
    async def _hosting(tool: str, arguments: dict) -> dict:
        try:
            incoming = get_http_headers(include_all=True)
        except Exception:
            incoming = {}
        headers = {"Content-Type": "application/json"}
        if incoming.get("x-api-key"):
            headers["X-API-Key"] = incoming["x-api-key"]
        elif incoming.get("authorization"):
            headers["Authorization"] = incoming["authorization"]
        else:
            return {"error": "UNAUTHORIZED", "detail": "send your WebRobot API key"}
        base = os.environ.get("WEBROBOT_CONSOLE_URL", "https://www.webrobot.eu").rstrip("/")
        message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}
        async with httpx.AsyncClient(timeout=httpx.Timeout(300.0, connect=15.0)) as console:
            r = await console.post(f"{base}/api/app-hosting/mcp", json=message, headers=headers)
        try:
            body = r.json()
        except Exception:
            return {"error": f"HTTP_{r.status_code}", "detail": r.text[:300]}
        if r.status_code >= 300 or "result" not in body:
            return {"error": f"HTTP_{r.status_code}", "detail": body.get("error", body)}
        text = body["result"]["content"][0]["text"]
        if body["result"].get("isError"):
            return {"error": "HOSTING_ERROR", "detail": text}
        return json.loads(text)

    @mcp.tool(name="hostingDescribeSystem")
    async def hosting_describe_system(preset: str | None = None, image: str | None = None,
                                      domain: str | None = None) -> dict:
        """App Hosting (preview, super_admin): the SystemArchitecture manifest schema,
        plan limits and, with `preset` (laravel | nextjs | node-api), a ready-made
        fragment for your `image` and `domain`. Read it before writing a manifest."""
        args = {k: v for k, v in {"preset": preset, "image": image, "domain": domain}.items() if v}
        return await _hosting("describe_system", args)

    @mcp.tool(name="hostingValidateSystem")
    async def hosting_validate_system(architecture: dict) -> dict:
        """App Hosting: check a SystemArchitecture manifest (errors, warnings, values a
        person must enter, domains). Changes nothing."""
        return await _hosting("validate_system", {"architecture": architecture})

    @mcp.tool(name="hostingClusterStatus")
    async def hosting_cluster_status(credentialId: str, system: str) -> dict:
        """App Hosting: state, VMs and pods of a system's cluster. `credentialId` is a
        Hetzner cloud credential of yours, `system` is metadata.name of the manifest."""
        return await _hosting("cluster_status", {"credentialId": str(credentialId), "system": system})

    @mcp.tool(name="hostingPublishSystem")
    async def hosting_publish_system(credentialId: str, architecture: dict) -> dict:
        """App Hosting: apply a manifest to the system's EXISTING cluster. Ask the user
        first. It cannot create or delete clusters, set passwords or registry logins,
        open public ports or remove components (they come back as `obsolete`)."""
        return await _hosting("publish_system", {"credentialId": str(credentialId), "architecture": architecture})

    @mcp.tool(name="executeJob_1")
    async def execute_job(projectId: str, jobId: str, engine: str | None = None,
                          camoufoxMode: str | None = None,
                          elasticBrowserVmCount: int | None = None,
                          elasticBrowserCloudCredentialId: int | None = None,
                          useEphemeralElasticBrowserVms: bool | None = None,
                          elasticBrowserVmLifecycle: str | None = None,
                          options: dict | None = None) -> dict:
        """Execute a job in a project (POST /webrobot/api/projects/id/{projectId}/jobs/{jobId}/execute).

        `engine`: "scrapy" runs the pipeline on the lightweight Scrapy ingestion engine (Ray job)
        instead of the default distributed Spark engine — only for ingestion-only pipelines
        (fetch/visit/explore/join/flatSelect/extract); analytics/LLM stages are rejected and must
        use Spark. Omit for the default Spark engine.

        BYOC elastic browser VMs (Camoufox on the tenant's own cloud — works for BOTH scrapy and
        Spark; the user picks in-cluster vs BYOC per run):
        - `camoufoxMode`: "IN_CLUSTER" (shared Camoufox pool, no VM) or "EXTERNAL_VM" (provision a
          per-tenant Camoufox VM via Ansible). Omit → in-cluster shared.
        - `elasticBrowserVmCount`: number of browser VMs to scale the tenant fleet to for THIS run
          (always tied to the run; clamped to the plan's max).
        - `elasticBrowserCloudCredentialId`: cloud_credential id holding the tenant's Hetzner token.
        - `useEphemeralElasticBrowserVms`: true to enable the Ansible/Camoufox VM path (required for
          super_admin submits to provision instead of using the shared cluster).
        - `elasticBrowserVmLifecycle`: VM teardown strategy. DEFAULT "TEARDOWN_ALWAYS" (VM torn down
          when the run reaches a terminal state — COMPLETED or FAILED). Override with "KEEP" (keep
          the fleet up; tear down explicitly later) or "TEARDOWN_ON_JOB_SUCCESS" (keep on failure
          for debugging).

        `options`: any extra execution-request fields merged into the body (e.g. iextractVisionValidate,
        hitlAwait). Returns the submission result (executionId + status; "PROVISIONING" for async BYOC)."""
        body: dict = dict(options or {})
        if engine:
            body["engine"] = engine
        if camoufoxMode is not None:
            body["camoufoxMode"] = camoufoxMode
        if elasticBrowserVmCount is not None:
            body["elasticBrowserVmCount"] = elasticBrowserVmCount
        if elasticBrowserCloudCredentialId is not None:
            body["elasticBrowserCloudCredentialId"] = elasticBrowserCloudCredentialId
        if useEphemeralElasticBrowserVms is not None:
            body["useEphemeralElasticBrowserVms"] = useEphemeralElasticBrowserVms
        if elasticBrowserVmLifecycle is not None:
            body["elasticBrowserVmLifecycle"] = elasticBrowserVmLifecycle
        return await _post(f"/webrobot/api/projects/id/{projectId}/jobs/{jobId}/execute", body)

    @mcp.tool(name="saveGeneratedPipeline")
    async def save_generated_pipeline(pipeline_name: str, pipeline_yaml: str,
                                      organization_id: int | str | None = None,
                                      engine: str | None = None,
                                      execute: bool | str | None = None,
                                      datasetId: int | str | None = None) -> dict:
        """Salva (upsert per nome) una pipeline nel mirror tenant e, con execute, la avvia.

        `organization_id` e' l'organizzazione a cui ASSEGNARE la pipeline; omesso, vale quella di
        chi chiama. Serve ad assistere un cliente nel setup: chi costruisce la pipeline non e' chi
        la possiede. Non e' un permesso in piu' — l'API lo concede a un super_admin e a un'agenzia
        rivenditrice verso i propri tenant figli, e risponde 403 a chiunque altro punti a
        un'organizzazione non sua. Una chiave super_admin non ha organizzazione propria, quindi
        senza questo campo il salvataggio risponde 401: per lei il campo e' obbligatorio.

        `engine` vale per l'eventuale esecuzione immediata: "scrapy" | "analytics" | "hybrid",
        omesso = Spark. POSTs to /webrobot/api/tenant/save-generated-pipeline."""
        body: dict = {"pipeline_name": pipeline_name, "pipeline_yaml": pipeline_yaml}
        # Gli argomenti arrivano spesso come stringa anche quando il tipo dichiarato e' int/bool:
        # l'API vuole organization_id come stringa, quindi si normalizza qui invece di fidarsi.
        if organization_id is not None:
            body["organization_id"] = str(organization_id)
        if engine:
            body["engine"] = engine
        if execute is not None:
            body["execute"] = execute if isinstance(execute, bool) else \
                str(execute).strip().lower() in ("true", "1", "yes")
        if datasetId is not None:
            body["datasetId"] = int(datasetId)
        return await _post("/webrobot/api/tenant/save-generated-pipeline", body)

    @mcp.tool(name="getStage")
    async def get_stage(name: str | None = None, stage_name: str | None = None) -> dict:
        """One ETL stage of the catalogue by name (or alias): its arguments, description and a YAML
        example. GET /webrobot/api/manifest/stages/{name}. Pass the stage as `name` (or `stage_name`,
        e.g. "resilientExplore"). To browse or search many stages use listStages."""
        n = (name or stage_name or "").strip()
        if not n:
            return {"error": "pass the stage name as `name` (e.g. resilientExplore)"}
        from urllib.parse import quote
        return await _get(f"/webrobot/api/manifest/stages/{quote(n, safe='')}", {})

    def _org_params(organization_id):
        return {"organizationId": str(organization_id)} if organization_id not in (None, "") else {}

    @mcp.tool(name="fineTuningList")
    async def fine_tuning_list(organization_id: int | str | None = None, limit: int = 50) -> dict:
        """The organization's FineTunings (manifest kind FineTuning), newest first: id, name, status
        (pending | etl | preparing | training | evaluating | completed | failed | cancelled), statusMessage,
        spec, metrics, adapter. `organization_id` only for super_admin. GET /webrobot/api/fine-tuning."""
        params = _org_params(organization_id)
        params["limit"] = limit
        return await _get("/webrobot/api/fine-tuning", params)

    @mcp.tool(name="fineTuningStatus")
    async def fine_tuning_status(id: int | str, organization_id: int | str | None = None) -> dict:
        """Where a FineTuning is: status + statusMessage, the current stage job, and metrics as the stages
        finish — metrics.preparation {trainExamples, validationExamples, train, validation}, metrics.training
        {lossBefore, lossAfter, output = adapter path}, metrics.evaluation.evaluation {base: {exactMatch, f1},
        adapter: {exactMatch, f1}}. The platform advances it by itself every 30 s: poll this, do not restart it.
        GET /webrobot/api/fine-tuning/{id}."""
        return await _get(f"/webrobot/api/fine-tuning/{id}", _org_params(organization_id))

    @mcp.tool(name="fineTuningStart")
    async def fine_tuning_start(id: int | str, organization_id: int | str | None = None) -> dict:
        """Starts a FineTuning applied with manifestApply: runs the ETL job when the data must be collected
        (spec.data.run), then examples -> training -> evaluation on RunPod. SPENDS MONEY: only after the
        person confirmed the cost ceiling returned by manifestApply (ceilingUsd / ceilingCredits). SaaS
        organizations pay in credits and are refused when the balance does not cover the ceiling; BYOC ones
        pay RunPod on their own key. POST /webrobot/api/fine-tuning/{id}/start."""
        r = await client.post(f"/webrobot/api/fine-tuning/{id}/start", params=_org_params(organization_id), json={})
        if r.status_code >= 400:
            return {"error": f"HTTP {r.status_code}", "detail": r.text[:600]}
        return r.json()

    @mcp.tool(name="fineTuningCancel")
    async def fine_tuning_cancel(id: int | str, organization_id: int | str | None = None) -> dict:
        """Cancels a running FineTuning: deletes the current RunPod pod (the time used so far is charged to
        SaaS organizations). An ETL already running is left to finish. POST /webrobot/api/fine-tuning/{id}/cancel."""
        r = await client.post(f"/webrobot/api/fine-tuning/{id}/cancel", params=_org_params(organization_id), json={})
        if r.status_code >= 400:
            return {"error": f"HTTP {r.status_code}", "detail": r.text[:600]}
        return r.json()

    @mcp.tool(name="llmGatewayDeployments")
    async def llm_gateway_deployments(organization_id: int | str | None = None) -> dict:
        """Open-weight models the organization is serving on RunPod behind the OpenAI-compatible gateway:
        model (the name clients put in `model`), baseModel (also served when the model is a LoRA adapter), gpu,
        costPerHr, startedAt, stopsAt (hour cap), ready (vLLM answering; false while loading, typically 3-10 min).
        `gateway` is the base_url for clients. GET /webrobot/api/llm-gateway/deployments."""
        return await _get("/webrobot/api/llm-gateway/deployments", _org_params(organization_id))

    @mcp.tool(name="llmGatewayServe")
    async def llm_gateway_serve(model: str, gpu: str, hours: float = 1.0, adapter: str | None = None,
                                name: str | None = None, gpu_count: int = 1, max_model_len: int = 16384,
                                tool_call_parser: str | None = None, runpod_credential_id: int | None = None,
                                organization_id: int | str | None = None) -> dict:
        """Serves an open-weight model with vLLM on a RunPod GPU pod, reachable through the OpenAI-compatible
        gateway (chat/completions with streaming and tool calls) until `hours`, then the pod deletes itself.
        SPENDS MONEY: say the GPU's hourly price x hours and get the person's OK first.
        model: Hugging Face id (e.g. Qwen/Qwen3-4B-Instruct-2507) or an s3a:// model folder of the org;
        adapter: s3a:// LoRA adapter of a completed FineTuning (fineTuningStatus -> metrics.training.output),
        served as `name` next to the base model; gpu: RunPod GPU type id (e.g. 'NVIDIA RTX A5000');
        tool_call_parser: vLLM parser for tool calls (default hermes for Qwen, 'none' to disable).
        Who pays: SaaS organizations in credits (refused if the balance does not cover the ceiling), BYOC ones
        on their own RunPod key (runpod_credential_id required). POST /webrobot/api/llm-gateway/deployments."""
        body = {"model": model, "runpodGpuType": gpu, "runpodHours": hours, "runpodGpuCount": gpu_count,
                "maxModelLen": max_model_len}
        if adapter: body["adapter"] = adapter
        if name: body["name"] = name
        if tool_call_parser: body["toolCallParser"] = tool_call_parser
        if runpod_credential_id is not None: body["runpodCredentialId"] = runpod_credential_id
        r = await client.post("/webrobot/api/llm-gateway/deployments", params=_org_params(organization_id), json=body)
        if r.status_code >= 400:
            return {"error": f"HTTP {r.status_code}", "detail": r.text[:600]}
        return r.json()

    @mcp.tool(name="llmGatewayStop")
    async def llm_gateway_stop(execution_id: str, organization_id: int | str | None = None) -> dict:
        """Stops a served model now (deletes its RunPod pod; the time used is charged to SaaS organizations).
        DELETE /webrobot/api/llm-gateway/deployments/{executionId}."""
        r = await client.delete(f"/webrobot/api/llm-gateway/deployments/{execution_id}", params=_org_params(organization_id))
        if r.status_code >= 400:
            return {"error": f"HTTP {r.status_code}", "detail": r.text[:600]}
        return r.json()

    @mcp.tool(name="llmGatewayUsage")
    async def llm_gateway_usage(hours: int = 24, organization_id: int | str | None = None) -> dict:
        """Tokens through the gateway in the last `hours`, per model and target ('serve' = own RunPod pod, or
        the provider of the org's LLM credential), with requests and average latency, plus the serve pods' cost
        (servePodCostUsd): the figures to compare an own pod with per-token pricing.
        GET /webrobot/api/llm-gateway/usage."""
        params = _org_params(organization_id)
        params["hours"] = hours
        return await _get("/webrobot/api/llm-gateway/usage", params)

    @mcp.tool(name="manifestValidate")
    async def manifest_validate(yaml: str) -> dict:
        """Dry-run a manifest YAML (no DB writes): parses + reports what would change. For a FineTuning it
        checks the spec (columns of the dataset vs {placeholders}, model, method, GPU, who pays) and returns
        the cost ceiling (ceilingUsd, and ceilingCredits for SaaS organizations).
        A `kind: Pipeline` document needs `metadata.category` (the agent category it is linked to,
        e.g. data_engineer) — without it validation fails with "Pipeline.metadata.category is required".
        NB cross-doc refs to not-yet-created entities (e.g. a Pipeline referencing a
        Project defined in the same manifest) report 'not found' in validate — that's
        expected; they resolve at apply time via tier ordering. POSTs to
        /webrobot/api/manifest/validate."""
        return await _post("/webrobot/api/manifest/validate", {"yaml": yaml})


def _register_billing_plan_tools(mcp: FastMCP, client) -> None:
    """Creazione e aggiornamento dei piani di fatturazione, con il corpo costruito a mano.

    Gli strumenti generati da `from_openapi` perdevano in SILENZIO i campi non stringa: su
    PUT /billing/plans/{id} passava solo `description`, mentre `is_active`, `setup_amount` ed
    `etl_entitlements` non arrivavano affatto e Jersey rispondeva 400 "No fields to update".
    Nessun errore indicava dove fossero finiti, il che rendeva il guasto quasi illeggibile.

    Qui il dizionario inviato lo costruiamo noi, quindi la traduzione dello schema non c'entra piu'.
    Solo i campi effettivamente passati finiscono nel corpo: un campo omesso resta invariato, che e'
    la semantica dell'endpoint — mandarli tutti azzererebbe quelli non specificati.
    """
    # I valori arrivano spesso come STRINGA anche quando il parametro e' dichiarato bool/dict/float:
    # dipende da come il client serializza gli argomenti. Se il tipo dichiarato e' stretto, la
    # validazione scarta il valore SENZA errore e il campo sparisce — che e' esattamente il difetto
    # da cui nasce questo file. Meglio accettare entrambe le forme e normalizzare qui.
    def _bool(v):
        if v is None or isinstance(v, bool):
            return v
        t = str(v).strip().lower()
        return True if t in ("true", "1", "yes") else False if t in ("false", "0", "no") else None

    def _num(v):
        if v is None or isinstance(v, (int, float)):
            return v
        try:
            return float(str(v).strip())
        except ValueError:
            return None

    def _obj(v):
        if v is None or isinstance(v, (dict, list)):
            return v
        try:
            parsed = json.loads(str(v))
            return parsed if isinstance(parsed, (dict, list)) else None
        except Exception:
            return None

    def _lista(v):
        if v is None or isinstance(v, list):
            return v
        parsed = _obj(v)
        return parsed if isinstance(parsed, list) else None

    def _corpo(**campi) -> dict:
        return {k: v for k, v in campi.items() if v is not None}

    async def _esito(r, inviato=None):
        if r.status_code >= 400:
            # Il corpo effettivamente spedito torna nell'errore. Senza, un campo che sparisce fra il
            # chiamante e qui e' indistinguibile da un campo rifiutato dal server, e si finisce a
            # correggere il lato sbagliato — e' gia' successo tre volte su questo endpoint.
            return {"error": f"HTTP {r.status_code}", "detail": r.text[:600], "inviato": inviato}
        try:
            return r.json()
        except Exception:
            return {"raw": r.text[:1000]}

    @mcp.tool(name="createBillingPlan")
    async def create_billing_plan(name: str, amount: float | str,
                                  currency: str = "eur", interval: str = "month",
                                  organizationId: int | str | None = None,
                                  setup_amount: float | str | None = None,
                                  description: str | None = None,
                                  features: list[str] | str | None = None,
                                  etl_entitlements: dict | str | None = None) -> dict:
        """Crea un piano di fatturazione. Con `organizationId` e' un piano SU MISURA per quella
        organizzazione, senza e' un piano standard del catalogo.

        `amount` e `setup_amount` sono in EURO, non in centesimi. Per byoc-hard la convenzione e'
        che `amount` sia il prezzo di UN SERVER al mese, non il totale del cluster.

        `etl_entitlements` e' l'oggetto jsonb delle abilitazioni; per il prezzo per nodo si usa
        {"pricing": {"model": "per_node", "min_nodes": 3, "unit": "server"}}.

        Creare il piano NON lo pubblica su Stripe: serve poi createCustomPlan con l'id restituito,
        altrimenti resta senza prezzo e il tenant non lo vede fra quelli acquistabili.
        """
        payload = _corpo(name=name, amount=_num(amount), currency=currency, interval=interval,
                         organizationId=_num(organizationId) and int(_num(organizationId)),
                         setup_amount=_num(setup_amount), description=description,
                         features=_lista(features), etl_entitlements=_obj(etl_entitlements))
        return await _esito(await client.post("/webrobot/api/billing/plans", json=payload), payload)

    @mcp.tool(name="updateBillingPlan")
    async def update_billing_plan(id: int | str,
                                  name: str | None = None,
                                  description: str | None = None,
                                  amount: float | str | None = None,
                                  setup_amount: float | str | None = None,
                                  currency: str | None = None,
                                  interval: str | None = None,
                                  is_active: bool | str | None = None,
                                  features: list[str] | str | None = None,
                                  etl_entitlements: dict | str | None = None) -> dict:
        """Aggiorna un piano di fatturazione. Solo super_admin.

        Si inviano SOLTANTO i campi passati: quelli omessi restano invariati. `is_active` a false
        toglie il piano dal listino senza cancellarlo.
        """
        payload = _corpo(name=name, description=description, amount=_num(amount),
                         setup_amount=_num(setup_amount), currency=currency, interval=interval,
                         is_active=_bool(is_active), features=_lista(features),
                         etl_entitlements=_obj(etl_entitlements))
        if not payload:
            return {"error": "nessun campo da aggiornare",
                    "ricevuto_dal_chiamante": {k: repr(v) for k, v in {
                        "name": name, "description": description, "amount": amount,
                        "setup_amount": setup_amount, "currency": currency, "interval": interval,
                        "is_active": is_active, "features": features,
                        "etl_entitlements": etl_entitlements}.items() if v is not None}}
        return await _esito(await client.put(f"/webrobot/api/billing/plans/{int(_num(id))}", json=payload), payload)


def _register_demo_tools(mcp: FastMCP, client) -> None:
    """Explicit, TYPED replacements for the opaque demo POST endpoints (whose
    OpenAPI body is a generic object). Field names match the Jersey handlers."""
    from urllib.parse import quote

    async def _post(path: str, payload: dict):
        r = await client.post(path, json=payload)
        if r.status_code >= 400:
            return {"error": f"HTTP {r.status_code}", "detail": r.text[:600]}
        try:
            return r.json()
        except Exception:
            return {"raw": r.text[:1000]}

    async def _get(path: str, params: dict | None = None):
        r = await client.get(path, params={k: v for k, v in (params or {}).items() if v is not None})
        if r.status_code >= 400:
            return {"error": f"HTTP {r.status_code}", "detail": r.text[:600]}
        try:
            return r.json()
        except Exception:
            return {"raw": r.text[:1000]}

    @mcp.tool(name="uploadDataset")
    async def upload_dataset(name: str, csv: str) -> dict:
        """Upload a CSV dataset via JSON (NOT multipart) and create a demo input
        dataset. Pass the raw CSV text in `csv` (first line = header). Returns
        {datasetId, name, ...}; pass the returned datasetId to executeDemo /
        saveGeneratedPipeline as the pipeline input.

        Replaces the auto-generated multipart upload-dataset tool, which fails
        over MCP with HTTP 415 (JSON-RPC can't send multipart/form-data). Demo
        scope is size-capped; for large/org-scoped uploads use the authenticated
        main API (/webrobot/api/datasets/upload-json)."""
        return await _post("/webrobot/api/demo/create-dataset", {"name": name, "csv": csv})

    @mcp.tool(name="generatePipeline")
    async def generate_pipeline(prompt: str) -> dict:
        """Generate a pipeline manifest from a natural-language description.
        Returns {pipeline_name, pipeline_yaml}."""
        return await _post("/webrobot/api/demo/generate-pipeline", {"prompt": prompt})

    @mcp.tool(name="saveGeneratedPipeline")
    async def save_generated_pipeline(pipeline_name: str, pipeline_yaml: str,
                                      execute: bool = False, dataset_id: int | None = None) -> dict:
        """Save a pipeline (upsert by name as 'Generated: <name>'). execute=True also
        runs it; dataset_id attaches a pre-uploaded input dataset."""
        body = {"pipeline_name": pipeline_name, "pipeline_yaml": pipeline_yaml, "execute": execute}
        if dataset_id is not None:
            body["datasetId"] = dataset_id
        return await _post("/webrobot/api/demo/save-generated-pipeline", body)

    @mcp.tool(name="wizardValidate")
    async def wizard_validate(yaml: str, session_id: str | None = None) -> dict:
        """VALIDATE a pipeline YAML on Camoufox (dry-run) and return sample rows.
        NB the field is `yaml` (full pipeline YAML), not pipeline_yaml. session_id
        reuses a live designer session. Returns {valid, records, record_count, steps}."""
        body = {"yaml": yaml}
        if session_id:
            body["session_id"] = session_id
        return await _post("/webrobot/api/demo/wizard/validate", body)

    @mcp.tool(name="executeDemo")
    async def execute_demo(pipeline_name: str, limit: int = 10, dataset_id: int | None = None,
                           execution_mode: str = "shared", hetzner_api_key: str | None = None,
                           engine: str | None = None) -> dict:
        """Run a saved demo pipeline. limit clamped 5–10. execution_mode 'shared'
        (default) or 'byoc' (needs hetzner_api_key → runs on the user's Hetzner VMs).
        `engine`: set to "scrapy" to run a SMALL ingestion-only pipeline (fetch/wget/visit/
        explore/join/flatSelect/extract — NO analytics/LLM/intelligent stages) on the
        lightweight Scrapy engine (Ray, no code-gen) instead of the default distributed
        Spark engine; rejected (with the unsupported stages) if the pipeline needs analytics.
        Omit `engine` for the default Spark engine.
        Returns an execution map with execution_id (poll the output/status tools)."""
        params: dict = {"limit": limit}
        if dataset_id is not None:
            params["datasetId"] = dataset_id
        body: dict = {"parameters": params, "executionMode": execution_mode}
        if engine:
            body["engine"] = engine
        if execution_mode.lower() == "byoc" and hetzner_api_key:
            body["cloudCredentials"] = {"hetznerApiKey": hetzner_api_key}
        return await _post(f"/webrobot/api/demo/execute/{quote(pipeline_name)}", body)

    @mcp.tool(name="inferVariables")
    async def infer_variables(pipeline_yaml: str, dataset_columns: list[str] | None = None) -> dict:
        """Detect templatizable variables (keywords in url/selectors) to bind to a
        dataset column for a per-row sweep. Returns {variables:[...]}."""
        body: dict = {"pipeline_yaml": pipeline_yaml}
        if dataset_columns:
            body["dataset_columns"] = dataset_columns
        return await _post("/webrobot/api/demo/wizard/infer-variables", body)

    @mcp.tool(name="applyVariables")
    async def apply_variables(pipeline_name: str, pipeline_yaml: str) -> dict:
        """Persist a templatized pipeline (rewrites + saves the parameterized YAML)."""
        return await _post("/webrobot/api/demo/wizard/apply-variables",
                           {"pipeline_name": pipeline_name, "pipeline_yaml": pipeline_yaml})

    @mcp.tool(name="cmfOpen")
    async def cmf_open(url: str, country: str | None = None) -> dict:
        """Open a URL in a fresh Camoufox designer session (returns session_id +
        rewritten html). country = ISO-2 geo (DataImpulse __cr.<country> proxy)."""
        body = {"url": url}
        if country:
            body["country"] = country
        return await _post("/webrobot/api/demo/wizard/cmf/open", body)

    @mcp.tool(name="wizardInferSelector")
    async def wizard_infer_selector(intent: str, url: str | None = None,
                                    html: str | None = None, stage_name: str | None = None) -> dict:
        """Infer a CSS selector for `intent` on a page (pass url OR pre-rendered html)."""
        body = {"intent": intent}
        for k, v in (("url", url), ("html", html), ("stage_name", stage_name)):
            if v:
                body[k] = v
        return await _post("/webrobot/api/demo/wizard/infer-selector", body)

    @mcp.tool(name="wizardInferFields")
    async def wizard_infer_fields(intent: str, url: str | None = None, html: str | None = None,
                                  container_selector: str | None = None, stage_name: str | None = None) -> dict:
        """Infer field selectors (comma-list `intent`) within an optional
        container_selector (flatSelect segment → relative selectors)."""
        body = {"intent": intent}
        for k, v in (("url", url), ("html", html),
                     ("container_selector", container_selector), ("stage_name", stage_name)):
            if v:
                body[k] = v
        return await _post("/webrobot/api/demo/wizard/infer-fields", body)

    @mcp.tool(name="wizardInferSegment")
    async def wizard_infer_segment(url: str | None = None, html: str | None = None,
                                   segmentation_prompt: str | None = None) -> dict:
        """Infer the repeating-row segment selector (PTA) for flatSelect. url OR html."""
        body: dict = {}
        for k, v in (("url", url), ("html", html), ("segmentation_prompt", segmentation_prompt)):
            if v:
                body[k] = v
        return await _post("/webrobot/api/demo/wizard/infer-segment", body)

    @mcp.tool(name="ragQuery")
    async def rag_query(question: str, index_name: str, top_k: int = 5,
                        project_name: str | None = None,
                        filters: dict | None = None) -> dict:
        """Retrieve the top-k most relevant knowledge/style chunks from an external
        RAG index (LlamaCloud) to GROUND the answer in uploaded documents — pure
        retrieval, the agent itself reasons over the returned chunks.

        index_name selects the per-profile knowledge index (e.g. a founder's own
        index). top_k clamps how many chunks to return (default 5). Optional
        project_name (default 'webrobot') and metadata filters {key: value}.
        Returns {hits: [{text, score, metadata}], count, index_name}. The provider
        API key is resolved server-side from cloud_credentials — NEVER pass keys here."""
        body: dict = {"question": question, "index_name": index_name, "top_k": top_k}
        if project_name:
            body["project_name"] = project_name
        if filters:
            body["filters"] = filters
        return await _post("/webrobot/api/demo/rag/query", body)

    # ragEnsureIndex (RAG index creation) is intentionally NOT exposed to the agent.
    # Creating/writing RAG indexes is admin-only: the public demo /rag/index (and
    # /rag/ingest) write endpoints were removed to prevent RAG poisoning. The agent
    # gets READ-ONLY RAG access (ragQuery + ragIndexStatus); writes go through the
    # authenticated main API (RagQueryApiV10), admin only.

    @mcp.tool(name="webSearch")
    async def web_search(query: str, num: int = 5) -> dict:
        """Search the web (Google) to find pages/sites/context that SUPPORT setting
        up a scrape — locate a target listing/detail page, find docs, or verify a
        fact. Returns {results:[{title, link, snippet, source}]}. This is discovery
        only; scrape the chosen URL with the WebRobot pipeline/Camoufox tools."""
        return await _get("/webrobot/api/demo/search", {"q": query, "num": num})

    @mcp.tool(name="ragIndexStatus")
    async def rag_index_status(index_name: str, project_name: str | None = None) -> dict:
        """Indexing status of the documents in a RAG index (LlamaCloud parses +
        embeds asynchronously). Returns {total, indexed, ready, by_status,
        files:[{name,status}]}. Poll until ready=true before relying on ragQuery."""
        return await _get("/webrobot/api/demo/rag/status",
                          {"index_name": index_name, "project_name": project_name})


def build_server() -> FastMCP:
    scope = os.environ.get("MCP_SCOPE", "full").lower()
    if scope not in ("full", "demo"):
        print(f"  ! unknown MCP_SCOPE={scope!r}, falling back to 'full'", file=sys.stderr)
        scope = "full"

    base_url, _auth, _auth_source = _load_config()

    # full scope is a PROXY: the end-user's credential is forwarded per-request
    # (see _forward_client_auth), so no server-side key is loaded or required.
    auth_mode = "proxy (per-request client credential)" if scope == "full" else "public/no-auth"

    print(
        f"  ┌─ WebRobot MCP\n"
        f"  │  base_url:    {base_url}\n"
        f"  │  scope:       {scope}\n"
        f"  │  auth:        {auth_mode}\n"
        f"  └─",
        file=sys.stderr,
    )

    spec = _fetch_spec(base_url)
    client = _build_httpx_client(base_url, scope)

    server_name = "WebRobot Demo" if scope == "demo" else "WebRobot"
    mcp = FastMCP.from_openapi(
        openapi_spec=spec,
        client=client,
        name=server_name,
        route_maps=_route_maps_for_scope(scope),
    )

    # The opaque/multipart endpoints were EXCLUDED above; add typed replacements.
    if scope == "demo":
        _register_demo_tools(mcp, client)
    else:
        _register_full_tools(mcp, client)
        _register_billing_plan_tools(mcp, client)

    # Liveness — used by k8s probes when transport=http.
    @mcp.custom_route("/health", methods=["GET"])
    async def health(_req: Request) -> JSONResponse:
        return JSONResponse({"status": "ok", "scope": scope, "base_url": base_url})

    return mcp


def main() -> None:
    mcp = build_server()
    transport = os.environ.get("MCP_TRANSPORT", "stdio").lower()
    if transport == "http":
        host = os.environ.get("MCP_HOST", "0.0.0.0")
        port = int(os.environ.get("MCP_PORT", "8080"))
        path = os.environ.get("MCP_PATH", "/mcp")
        # Stateless HTTP → each request is self-contained (no per-pod in-memory
        # MCP session). Required to run >1 replica without sticky routing: a
        # stateful server keeps the session in RAM, so initialize on pod A and
        # follow-up calls on pod B fail with "session not found". Default ON so
        # the deployment scales horizontally; set MCP_STATELESS=0 to revert.
        # (FastMCP ≥2.3.4 takes transport settings on run(), not the ctor.)
        stateless = os.environ.get("MCP_STATELESS", "true").lower() not in ("0", "false", "")
        print(
            f"  → starting HTTP transport on {host}:{port}{path} (stateless={stateless})",
            file=sys.stderr,
        )
        mcp.run(transport="http", host=host, port=port, path=path,
                stateless_http=stateless)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
