---
name: "webrobot-app-hosting"
description: "Describe, validate and publish a generic application stack (WordPress, Laravel, Next.js, Node, databases, workers, cron) to an existing WebRobot App Hosting cluster with a SystemArchitecture manifest, and check the cluster status. Preview. Use when the user wants to deploy or change their own application stack (not a data pipeline and not a vertical AI app)."
argument-hint: "[what to host, or \"publish <system.yaml>\" / \"status <system>\"]"
user-invocable: true
---

# WebRobot App Hosting (preview)

A **system** is described by one `SystemArchitecture` manifest: its components and which of them talk to each other.
WebRobot compiles it to Kubernetes and applies it to the system's cluster, which runs on the cloud account of the
user's provider. For data pipelines use `webrobot-pipeline`; for AI-agent web apps use `webrobot-app-builder`.

**Preview**: publishing is open to enabled organizations only. The cloud provider bills the cluster's servers and disks
to the user.

## Tools (on the `webrobot` MCP server)

| Tool | Params | Does |
|------|--------|------|
| `hostingDescribeSystem` | `preset`, `image`, `domain` | Manifest schema and plan limits; with `preset` (`laravel` / `nextjs` / `node-api`) a ready-made fragment for `image` and `domain`. Read it before writing a manifest |
| `hostingValidateSystem` | `architecture` | Errors, warnings, values a person must enter, domains. Changes nothing |
| `hostingPublishSystem` | `credentialId`, `architecture` | Applies the manifest to the system's **existing** cluster |
| `hostingClusterStatus` | `credentialId`, `system` | State, nodes and pods of the cluster (`system` = `metadata.name`) |

## Workflow

1. `hostingDescribeSystem` (with a `preset` if one fits) to get the schema and plan limits.
2. Write the manifest.
3. `hostingValidateSystem`; fix every error, and list for the user the values a person must enter.
4. Ask the user for the **id of the connected cloud account** (`credentialId`). The user connects cloud accounts in the WebRobot console
   (https://www.webrobot.eu); this plugin cannot list or create them. Never ask for or print a provider token.
5. Show the user what will change and **ask for confirmation**, then `hostingPublishSystem`.
6. `hostingClusterStatus` until the pods are ready.

**The tools cannot** create or delete clusters, set passwords or registry logins, open public (non-HTTP) ports or remove
components (removed components come back as `obsolete`). A person does these in the console (**Studio → App
Hosting**). Do not try to work around it.

## The manifest

```yaml
apiVersion: webrobot.eu/v1alpha1
kind: SystemArchitecture
metadata: { name: shop }
spec:
  hosting: { ... }        # copy the block and plan values returned by hostingDescribeSystem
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
- Map them to the application's variables with `$(NAME)`. WordPress example (`wordpress:6-apache`, storage
  `/var/www/html`, mysql `db` with `MYSQL_DATABASE: wordpress`): `WORDPRESS_DB_HOST: "$(DB_HOST)"`,
  `WORDPRESS_DB_PASSWORD: "$(DB_PASSWORD)"`, `WORDPRESS_DB_USER: root`, `WORDPRESS_DB_NAME: wordpress`.
- Secrets are **names** (`secrets: [APP_KEY]`, `secretsFrom`); the values are typed in the console.
- Private registries: `spec.registries: [{ name, server }]`; the login is typed in the console.
- High availability needs 3 stable nodes; 2 do not give it. Node pools and sizes are fixed when the cluster is created.

## Domains

The user points the domain at the cluster's addresses (the console's "Check domains" shows the records); certificates
are issued automatically once DNS resolves.

## Limits to state plainly

No database backups, no application logs in the console yet, no Redis/Postgres clustering. Deleting a cluster (done in
the console) leaves its data volumes, and their cost, for the user to remove. Hosting manifests are **not** part of
`manifestApply`.
