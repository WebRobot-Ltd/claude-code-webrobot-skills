---
name: "webrobot-app-hosting"
description: "Host generic containers and Kubernetes apps (WordPress, Laravel, Next.js, Node, databases, workers, cron) on a dedicated cluster in the customer's own Hetzner account with WebRobot App Hosting — the SystemArchitecture manifest, validating and publishing it, cluster status, custom domains, and what an agent may not do. Preview, super_admin only. Use when the user wants to deploy or change their own application stack (not a data pipeline and not a vertical AI app)."
argument-hint: "[what to host, or \"publish <system.yaml>\" / \"status <system>\"]"
user-invocable: true
---

# WebRobot App Hosting (preview)

A **system** is described by one `SystemArchitecture` manifest: components and who talks to whom. WebRobot compiles it
to Kubernetes and applies it to a k3s cluster **in the customer's Hetzner account** (BYOC). No Spark or big-data ETL
here; for pipelines use `webrobot-pipeline`, for AI-agent web apps `webrobot-app-builder`.

**Preview**: publishing is open to the platform super admin and to admins of enabled organizations only. Plans: €19/month up to 8 VMs, €79/month up to 20 VMs (stable
base included); not yet purchasable. Hetzner bills the VMs and disks to the customer.

## Tools (on the `webrobot` MCP server)

| Tool | Does |
|------|------|
| `hostingDescribeSystem` | Manifest schema, plan limits; `preset` laravel / nextjs / node-api with `image` and `domain` |
| `hostingValidateSystem` | Errors, warnings, values a person must enter, domains. Changes nothing |
| `hostingClusterStatus` | State, VMs, pods (`credentialId`, `system`) |
| `hostingPublishSystem` | Applies the manifest to an **existing** cluster |

Order: describe → write the manifest → validate → **ask the user** → publish → status until pods are ready.
`credentialId` is a Hetzner cloud credential of the organization (`getAllCloudCredentials`; never print its token).

**An agent cannot** create or delete clusters, enter passwords or registry logins, open public (non-HTTP) ports,
change the firewall or remove components (they are returned as `obsolete`). A person does these in the console
(**Studio → App Hosting**). Do not try to work around it.

## The manifest

```yaml
apiVersion: webrobot.eu/v1alpha1
kind: SystemArchitecture
metadata: { name: shop }
spec:
  hosting: { mode: byoc, plan: hosting-19, location: nbg1, stable: { nodes: 1, type: cpx22 },
             elastic: [{ name: burst, type: cpx22, min: 0, max: 4 }] }
  components:
    - { name: web, kind: service, image: ghcr.io/acme/shop:1.0, port: 3000, expose: { domain: shop.example.com },
        env: { DATABASE_URL: "postgres://postgres:$(DB_PASSWORD)@db:5432/app" } }
    - { name: db, kind: postgres, storage: { sizeGb: 20 }, env: { POSTGRES_DB: app } }
  connections:
    - { from: web, to: db }
```

- `kind`: `service`, `worker`, `job`, `cron`, `postgres`, `mysql`, `redis` (databases use platform images).
- A connection gives the source `<TO>_HOST`, `<TO>_PORT` and, for databases, `<TO>_PASSWORD`. Only connected
  components can reach each other.
- Rename them for the application with `$(NAME)`, e.g. WordPress (`wordpress:6-apache`, storage `/var/www/html`, mysql
  `db` with `MYSQL_DATABASE: wordpress`): `WORDPRESS_DB_HOST: "$(DB_HOST)"`, `WORDPRESS_DB_PASSWORD:
  "$(DB_PASSWORD)"`, `WORDPRESS_DB_USER: root`, `WORDPRESS_DB_NAME: wordpress`.
- Secrets are **names** (`secrets: [APP_KEY]`, `secretsFrom`); values are typed in the console at publish time.
- Private registries: `spec.registries: [{ name, server }]`; the login is typed in the console.
- `stable.nodes`: 1, 2 or 3. **High availability needs 3**; 2 do not give it. Data stays on stable VMs.
- Pools and VM types are fixed when the cluster is created.

## Domains

The customer points the domain at the cluster's VM addresses (the console's "Check domains" shows the records);
certificates are issued automatically once DNS resolves.

## Limits to say plainly

No database backups, no application logs in the console yet, no Redis/Postgres clustering. Deleting a cluster leaves
its data volumes (and their cost) for the customer to remove. These hosting manifests are **not** part of
`manifest apply`, the CLI or the SDKs.

## Without MCP

Same tools over HTTP (`X-API-Key: key_id:secret`):
`POST https://www.webrobot.eu/api/app-hosting/{status|publish|create|destroy|domains}` with
`{ "architecture": {...}, "credentialId": "..." }` (`destroy` also needs `"confirm": "<system>"`). `create` and
`destroy` start or remove billable VMs: run them only on the user's explicit request.
