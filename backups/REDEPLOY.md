# Taking WildfireDashboard offline / bringing it back

Last brought back up: 2026-11-28 (after an Aug 28 - Nov 28 2026 pause).
Steps below are what actually worked that time, not a plan.

## What "offline" actually means here

On 2026-08-28 the Railway deployments were removed to stop compute cost, but
the Railway **project, both services and the Postgres volume survived**
(project `zestful-perception`, environment `production`):

- `WildfireDashboard` service - settings (root dir `/backend`, branch
  `master`, auto-deploy on push) and all env vars were still there.
- `Postgres` service + `postgres-volume` - the database came back intact on
  redeploy (Postgres logs: "Database directory appears to contain a
  database; Skipping initialization", then crash recovery). No restore was
  needed.
- Domain `wildfiredashboard-production.up.railway.app` was kept, so nothing
  that hardcodes it needed changing (`deploy.sh`, the Batch job definition's
  `WILDFIRE_API_BASE_URL`, the backend's own `WILDFIRE_API_BASE_URL`).

AWS was never torn down: S3 frontend bucket + CloudFront `E1VCY3J0XQGN24`,
the SAR results bucket (~24 GB, all 7 acquisitions), Batch compute env /
queue / job definition, ECR repo and the CDSE secret all stay in place
(idle cost is small - mainly S3 storage).

## To take it offline again

1. `bash deploy-offline.sh` (Git Bash - see note below) - swaps `index.html`
   for the "Currently offline" page.
2. Railway → each service → Deployments → ⋮ on the active deployment →
   Remove. Don't delete the services or the volume - that's what made the
   2026-11 revival a non-event.

## To bring it back

1. **Railway**: open project `zestful-perception` → click `Postgres` →
   Deployments → ⋮ on the latest → Redeploy. Wait for "database system is
   ready to accept connections" in its logs. Then the same for
   `WildfireDashboard` (or just push to `master` - auto-deploy is on).
2. **Check the backend**: `/health` → `{"status":"ok"}`, `/api/status` →
   `"live"` within ~15 min, Deploy Logs show `NIFC ingestion succeeded`.
3. **Frontend**: from the repo root, in **Git Bash** (in PowerShell, plain
   `bash` launches WSL, which isn't set up on this machine):
   `& "C:\Program Files\Git\bin\bash.exe" deploy.sh`
   Then hard-refresh the site (Ctrl+Shift+R).

## Gotchas found on the 2026-11 revival

- **Unpinned dependencies broke the first redeploy.** A fresh build pulled
  SQLAlchemy 2.1, whose default driver for `postgresql://` switched to
  psycopg v3 (crash: `No module named 'psycopg'`). Fixed by pinning
  `backend/requirements.txt` and forcing `postgresql+psycopg2://` in
  `config.py`. If a later revival crashes at import, suspect version drift
  first.
- **Postgres public access is off** (removed at some point - no TCP proxy).
  The backend uses the private `postgres.railway.internal` URL, so it
  doesn't need it, and leaving it off avoids egress cost and exposure. The
  `DATABASE_PUBLIC_URL` in the local `.env` is therefore dead. For direct DB
  access, use `railway connect Postgres` (needs the Railway CLI) or
  temporarily add public access, rather than leaving it open.
- **Migrations run automatically** via the WildfireDashboard service's
  Railway Pre-deploy Command (`alembic upgrade head`, set 2026-11-28), so
  schema changes no longer need DB access from this machine. If that
  command fails, Railway aborts the deploy and keeps the previous one
  running - check the deployment's logs.
- **Don't set `DATABASE_PUBLIC_URL` on the Railway service** - `config.py`
  prefers it over `DATABASE_URL`, which would route the backend through the
  public proxy.
- **`CORS_ALLOWED_ORIGINS` on Railway must include
  `https://d3qmrxoydtsnh7.cloudfront.net`.** The local `.env` value is
  localhost-only - don't copy it across.
- **Startup race**: the first ingestion cycle can prune fires while the
  first exposure cycle is mid-list. Now handled (`exposure.py`), but the
  first cycle after a long pause still logs some noise.
- **Old fires come back as "historical"**: fires >100 acres are never
  pruned, so the summer fires stay in the DB. They're flagged `is_stale`
  (no longer in NIFC's feed, or not updated by NIFC in 60+ days - see
  `backend/app/staleness.py`), hidden from
  overview pages by default (SAR-assessed ones always shown), excluded from
  totals and today's priority ranking, and never recomputed.
- **Railway usage limits are workspace-wide** - check the workspace Usage
  page if NatCatDashboard is running in the same workspace, since both
  count against the same hard cap.

## Backup (safety net only - wasn't needed in 2026-11)

`backups/wildfiredashboard_backup_20260828T105032Z.sql` (gitignored, 128 MB,
Postgres 18.6 plain-SQL dump, alembic head `b40fad98c22b`: 448 fires, 7
acquisitions, 6 notes, 310 building_cache rows, 53,620 exposure_stats rows).
The live volume is ~36 min newer than this dump.

If the volume is ever lost: create a new Postgres 18 service, then restore
with a psql 17.6+ client (the dump uses `\restrict`, which older psql
rejects) - e.g. via Docker: `docker run --rm -i postgres:18 psql
"<DATABASE_PUBLIC_URL>" < backups/wildfiredashboard_backup_20260828T105032Z.sql`
(needs public access enabled temporarily). Then point the backend's
`DATABASE_URL` at it (preferably as `${{Postgres.DATABASE_URL}}`). Check
whether the new Railway URL differs and, if so, update `deploy.sh`, the
backend's `WILDFIRE_API_BASE_URL`, and re-register the Batch job definition
(its `WILDFIRE_API_BASE_URL` is baked in - `sar-compute/batch-job-definition.json`).
