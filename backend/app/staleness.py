"""Historical-fire rule: a fire NIFC's current feed no longer carries.

Every NIFC ingestion cycle re-stamps `ingested_at` on each fire still in
the feed (see ingestion.upsert_fires). A fire is "historical" (shown as
such in the UI) when its `ingested_at` falls more than
FIRE_HISTORICAL_GRACE_HOURS behind the *last successful* ingestion -
measured against the last success, not wall-clock time, so a NIFC/
network outage can never flip every fire to historical at once; only
NIFC actually dropping a fire while ingestion keeps succeeding can. The
grace window covers a fire briefly vanishing from one feed snapshot.

Why these fires are kept at all: fires over 100 acres are never pruned
(ingestion.prune_stale_fires mirrors NIFC's own retention), so after the
Aug-Nov 2026 downtime the DB kept ~344 summer fires NIFC no longer
reports - deliberately kept as demo/historical data, including all 7
SAR-assessed fires. Their exposure figures are frozen at the last compute
(exposure.fires_needing_recompute) and they're excluded from the active
priority ranking (routers/fires.py) - their perimeter can't change any
more, and today's ranking is about today's fires.
"""

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import get_settings
from .models import Fire, IngestionStatus


def historical_cutoff(session: Session) -> datetime | None:
    """Fires last ingested before this are historical. None (nothing is
    historical) if no ingestion has ever succeeded."""
    last_success = session.scalar(
        select(func.max(IngestionStatus.attempted_at)).where(IngestionStatus.succeeded.is_(True))
    )
    if last_success is None:
        return None
    return last_success - timedelta(hours=get_settings().fire_historical_grace_hours)


def is_fire_stale(fire: Fire, cutoff: datetime | None) -> bool:
    return cutoff is not None and fire.ingested_at < cutoff
