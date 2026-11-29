"""Peak priority tracking: the highest priority score each fire has reached
while live, persisted on `fires` (scores themselves are computed on the
fly and never stored). Lets a historical fire - which has no score today,
see staleness.py - still show it was once a top-ranked fire.

Runs after every exposure cycle (main.py), since exposure is what moves
scores most:
  1. Live fires: compute today's scores exactly as the API does
     (scoring.live_priority_scores) and raise each fire's stored peak if
     today's score beats it.
  2. One-time reconstruction for the pre-revival cohort: fires last seen
     before RECONSTRUCTION_COHORT_BEFORE (i.e. everything tracked before
     the Aug-Nov 2026 pause) never had a peak recorded. They're scored once
     as a group from their last known state - a close stand-in for the
     fire list they were actually ranked against in August - and marked
     peak_priority_reconstructed so the UI can say so. No Red Flag Warning
     bonus, since alert history wasn't stored. A known approximation, not a
     recorded fact.

Like the score itself, a peak is relative to the fires tracked at the time,
so a peak from a quiet week and one from a busy one aren't strictly
comparable.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import defer

from .db import SessionLocal
from .models import Fire
from .nws import fires_in_active_warnings, get_cached_alerts
from .priority import compute_priority_scores
from .scoring import latest_exposure_by_fire, live_priority_scores, stale_fire_ids

logger = logging.getLogger(__name__)

RECONSTRUCTION_COHORT_BEFORE = datetime(2026, 11, 28, tzinfo=timezone.utc)


def update_peak_priority_scores() -> None:
    session = SessionLocal()
    try:
        fires = list(session.scalars(select(Fire).options(defer(Fire.perimeter))).all())
        if not fires:
            return
        exposure_by_fire = latest_exposure_by_fire(session, [f.id for f in fires])
        stale_ids = stale_fire_ids(session, fires)
        now = datetime.now(timezone.utc)

        flagged = fires_in_active_warnings([f for f in fires if f.id not in stale_ids], get_cached_alerts())
        by_id = {f.id: f for f in fires}
        raised = 0
        for fire_id, score in live_priority_scores(fires, stale_ids, exposure_by_fire, flagged).items():
            fire = by_id[fire_id]
            if fire.peak_priority_score is None or score > float(fire.peak_priority_score):
                fire.peak_priority_score = score
                fire.peak_priority_at = now
                fire.peak_priority_reconstructed = False
                raised += 1

        cohort = [f for f in fires if f.id in stale_ids and f.ingested_at < RECONSTRUCTION_COHORT_BEFORE]
        missing = [f for f in cohort if f.peak_priority_score is None]
        if missing:
            cohort_scores = compute_priority_scores(cohort, exposure_by_fire, set())
            for fire in missing:
                fire.peak_priority_score = cohort_scores.get(fire.id, 0.0)
                fire.peak_priority_at = fire.ingested_at  # last seen in NIFC's feed
                fire.peak_priority_reconstructed = True

        session.commit()
        if raised or missing:
            logger.info("Peak priority: %d live peaks raised, %d reconstructed", raised, len(missing))
    finally:
        session.close()
