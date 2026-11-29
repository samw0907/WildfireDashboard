"""Historical-fire rule: a fire NIFC's current feed no longer carries, or
one it still carries but hasn't updated in FIRE_HISTORICAL_NO_UPDATE_DAYS.

Every NIFC ingestion cycle re-stamps `ingested_at` on each fire still in
the feed (see ingestion.upsert_fires). A fire is "historical" (shown as
such in the UI) when its `ingested_at` falls more than
FIRE_HISTORICAL_GRACE_HOURS behind the *last successful* ingestion -
measured against the last success, not wall-clock time, so a NIFC/
network outage can never flip every fire to historical at once; only
NIFC actually dropping a fire while ingestion keeps succeeding can. The
grace window covers a fire briefly vanishing from one feed snapshot.

Second arm: NIFC doesn't always drop finished fires promptly - some sit in
the feed for months with no update (Aspen Acres: 96% contained, last
updated Aug 2026). A fire whose `source_updated` is more than
FIRE_HISTORICAL_NO_UPDATE_DAYS behind the last successful ingestion is
historical too. Both arms are re-evaluated on every request, so a fresh
NIFC update (or the fire reappearing in the feed) makes it live again.

Why these fires are kept at all: fires over 100 acres are never pruned
(ingestion.prune_stale_fires mirrors NIFC's own retention), so after the
Aug-Nov 2026 downtime the DB kept ~344 summer fires NIFC no longer
reports - deliberately kept as demo/historical data, including all 7
SAR-assessed fires. Their exposure figures are frozen at the last compute
(exposure.fires_needing_recompute) and they're excluded from the active
priority ranking (routers/fires.py) - their perimeter can't change any
more, and today's ranking is about today's fires.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import get_settings
from .models import Fire, IngestionStatus


@dataclass(frozen=True)
class HistoricalCutoff:
    ingested_before: datetime  # not in the feed since this
    source_updated_before: datetime  # no NIFC update since this


def historical_cutoff(session: Session) -> HistoricalCutoff | None:
    """Cutoffs for the historical rule. None (nothing is historical) if no
    ingestion has ever succeeded."""
    last_success = session.scalar(
        select(func.max(IngestionStatus.attempted_at)).where(IngestionStatus.succeeded.is_(True))
    )
    if last_success is None:
        return None
    settings = get_settings()
    return HistoricalCutoff(
        ingested_before=last_success - timedelta(hours=settings.fire_historical_grace_hours),
        source_updated_before=last_success - timedelta(days=settings.fire_historical_no_update_days),
    )


def is_fire_stale(fire: Fire, cutoff: HistoricalCutoff | None) -> bool:
    if cutoff is None:
        return False
    return fire.ingested_at < cutoff.ingested_before or fire.source_updated < cutoff.source_updated_before
