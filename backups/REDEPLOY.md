# Redeploying after the 2026-08-28 Railway teardown

Backend + Postgres were deleted on Railway to stop ongoing compute cost
(no pause option available on the plan at the time). Frontend (S3/CloudFront)
and AWS Batch/ECR were left untouched - they don't cost anything meaningful
while idle, so there's nothing to restore there.

## What was saved

- Full DB backup: `backups/wildfiredashboard_backup_20260828T105032Z.sql`
  (verified: 448 fires, 7 acquisitions, 53,620 exposure_stats rows, 6 fire
  notes, 310 building_cache rows - a complete snapshot, not a partial one).
- The actual SAR result files (figures, rasters, GeoJSON) were never in
  Railway at all - they live in the S3 results bucket
  (`wildfiredashboard-sar-results-497537671259`), untouched by this
  teardown, so they survive regardless of the DB restore below.

## To bring the backend back up

1. Create a new Postgres service on Railway (or point at any Postgres 18+
   instance).
2. Restore the backup: `psql "<new DATABASE_PUBLIC_URL>" < backups/wildfiredashboard_backup_20260828T105032Z.sql`
   (or skip this entirely and let the app rebuild its own state from NIFC -
   the fire list will refill on its own; only the 7 acquisitions and their
   analyst notes are genuinely non-reconstructible, since re-running SAR
   costs real Batch compute again and old fires may no longer be in NIFC's
   live feed to re-ingest).
3. Create a new Railway web service from this repo's `backend/` directory
   (start command is already in `backend/Procfile`:
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
4. Set these environment variables (values are in the local `.env` at repo
   root - not reproduced here):
   `ADMIN_ACCESS_KEY`, `AWS_ACCESS_KEY_ID`, `AWS_REGION`,
   `AWS_SECRET_ACCESS_KEY`, `CDSE_PASSWORD`, `CDSE_USER`, `CENSUS_API_KEY`,
   `CORS_ALLOWED_ORIGINS`, `DATABASE_URL`, `DATABASE_PUBLIC_URL`,
   `EXPOSURE_STALENESS_HOURS` (=24, not 3 - see config.py comment),
   `NIFC_INGESTION_INTERVAL_MINUTES` (=15), `RECOMPUTE_API_KEY`,
   `SAR_BATCH_JOB_DEFINITION`, `SAR_BATCH_JOB_QUEUE`, `SAR_RESULTS_BUCKET`,
   `WILDFIRE_API_BASE_URL` (the new Railway URL, once known).
5. Update `WILDFIRE_API_BASE_URL` and the frontend's `VITE_API_BASE_URL`
   (in `deploy.sh`) if the new Railway URL differs from the old
   `wildfiredashboard-production.up.railway.app`.
6. Run `alembic upgrade head` from `backend/` (with `DATABASE_PUBLIC_URL`
   set) if restoring from a fresh empty DB rather than the SQL backup -
   not needed if you restored the backup above, since it already includes
   `alembic_version`.
7. Redeploy the frontend: `bash deploy.sh` from repo root (rebuilds against
   whatever `PRODUCTION_API_URL` is set inside it - update that constant
   first if the Railway URL changed).

## Not restored / accepted as gone

- Live NIFC ingestion obviously restarts fresh - any fires that dropped out
  of NIFC's feed during the downtime just won't reappear (expected, not a
  bug).
- Exposure/population data will need to recompute from scratch for any
  fire not restored from the SQL backup - normal first-run behavior, same
  as this project's very first deploy.
