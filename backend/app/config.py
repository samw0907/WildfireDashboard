from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .env lives at the repo root, one level above backend/
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    cors_allowed_origins: str = "http://localhost:5173"

    # Railway provides both: DATABASE_URL (internal hostname, only resolves inside
    # Railway's own network - this is what the deployed backend will use) and
    # DATABASE_PUBLIC_URL (external proxy, needed for local dev / Alembic runs
    # from this machine). Prefer the public one when both are set.
    database_url: str | None = None
    database_public_url: str | None = None

    nifc_ingestion_interval_minutes: int = 15
    # Was temporarily 3 (2026-08-02 to 2026-08-28) to backfill population
    # data faster after a sustained Census API failure window left ~half
    # of tracked fires with population_est null. Reverted back to 24 once
    # coverage stabilized (~69% populated, the realistic ceiling given the
    # separate known no_data cases) - the 3h setting meant 8x more
    # Overpass/Census recompute cycles than necessary across a growing
    # fire list, a real and unnecessary cost/load driver left running far
    # longer than intended.
    exposure_staleness_hours: int = 24
    # A fire missing from NIFC's current feed for this long (relative to
    # the last successful ingestion) is flagged historical in the API and
    # no longer recomputed (see staleness.py).
    fire_historical_grace_hours: int = 24
    # ...or still in the feed but with no NIFC update (source_updated) for
    # this long, relative to the last successful ingestion - catches fires
    # NIFC never formally closes out (e.g. Aspen Acres, last updated Aug).
    fire_historical_no_update_days: int = 60
    recompute_api_key: str | None = None
    census_api_key: str | None = None
    # Gates frontend-facing admin actions (mark-for-acquisition, confirm &
    # proceed, etc.) - a shared secret prompted once in the browser, not a
    # full login system (single operator, no multi-user need). Separate
    # from recompute_api_key, which is an API-only secret never entered
    # through the UI.
    admin_access_key: str | None = None

    # --- SAR compute dispatch (AWS Batch on Fargate - see DECISIONS.md
    # "SAR compute dispatch") ---
    aws_region: str = "eu-north-1"
    sar_results_bucket: str = "wildfiredashboard-sar-results-497537671259"
    sar_batch_job_queue: str | None = None
    sar_batch_job_definition: str | None = None
    # This backend's own public URL - passed into the Batch container so
    # entrypoint.py can call back into the same public API the frontend
    # uses (fire + acquisition data), rather than needing direct DB access.
    wildfire_api_base_url: str | None = None

    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.database_public_url or self.database_url
        if not url:
            raise RuntimeError("DATABASE_URL or DATABASE_PUBLIC_URL must be set")
        # Railway hands out plain postgresql:// URLs. Name the driver
        # explicitly so the dialect never depends on SQLAlchemy's default
        # (which switched from psycopg2 to psycopg v3 in 2.1).
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+psycopg2://" + url[len(prefix):]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
