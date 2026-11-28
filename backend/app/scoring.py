"""Shared scoring helpers used by both the API (routers/fires.py) and the
background peak-priority tracker (peak_priority.py), so "today's score"
is computed exactly the same way in both places."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import ExposureStat, Fire
from .priority import compute_priority_scores
from .staleness import historical_cutoff, is_fire_stale


def latest_exposure_by_fire(session: Session, fire_ids: list[str]) -> dict[str, list[ExposureStat]]:
    """exposure_stats keeps a full history (new rows per recompute), so this
    picks the newest row per (fire_id, buffer_meters) rather than reading a
    'latest' column that doesn't exist by design."""
    if not fire_ids:
        return {}

    rows = session.scalars(
        select(ExposureStat)
        .where(ExposureStat.fire_id.in_(fire_ids))
        .order_by(ExposureStat.fire_id, ExposureStat.buffer_meters, ExposureStat.computed_at.desc())
    ).all()

    latest: dict[tuple[str, int], ExposureStat] = {}
    for row in rows:
        key = (row.fire_id, row.buffer_meters)
        if key not in latest:
            latest[key] = row

    by_fire: dict[str, list[ExposureStat]] = {}
    for (fire_id, _band), row in latest.items():
        by_fire.setdefault(fire_id, []).append(row)
    return by_fire


def stale_fire_ids(session: Session, fires: list[Fire]) -> set[str]:
    cutoff = historical_cutoff(session)
    return {f.id for f in fires if is_fire_stale(f, cutoff)}


def live_priority_scores(
    fires: list[Fire], stale_ids: set[str], exposure_by_fire: dict, flagged: set[str]
) -> dict[str, float]:
    """Priority is relative to today's fire list, so historical fires are
    left out of the ranking entirely (no score -> shown as "-") rather than
    distorting the normalization for live fires."""
    live = [f for f in fires if f.id not in stale_ids]
    return compute_priority_scores(live, exposure_by_fire, flagged)
