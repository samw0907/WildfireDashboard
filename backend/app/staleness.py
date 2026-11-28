"""Stale-fire rule: a fire NIFC hasn't updated in FIRE_STALE_AFTER_DAYS.

Fires over 100 acres are never pruned (see ingestion.prune_stale_fires,
which mirrors NIFC's own retention), so after the Aug-Nov 2026 downtime
the DB kept ~366 summer fires that NIFC's live feed no longer carries.
They're kept deliberately, as demo data, but flagged so they don't
pass as current. Exposure for a stale fire is frozen at whatever was
last computed (see exposure.fires_needing_recompute): its perimeter
can't change any more, so re-fetching it daily from public Overpass/
Census would only add load.

The priority score still includes stale fires for now. Deferred
follow-up: score live fires only, and add a separate "peak priority"
for how serious a fire was at its worst (see PROGRESS.md backlog).
"""

from datetime import datetime, timedelta, timezone

from .config import get_settings
from .models import Fire


def stale_cutoff(now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return now - timedelta(days=get_settings().fire_stale_after_days)


def is_fire_stale(fire: Fire, cutoff: datetime | None = None) -> bool:
    return fire.source_updated < (cutoff or stale_cutoff())
