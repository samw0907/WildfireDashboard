import { useRef, useState } from 'react'
import { TooltipBubble } from './TooltipBubble'

export const HISTORICAL_TOOLTIP_TEXT =
  "No longer in NIFC's current feed - kept as historical data. Exposure figures are frozen at its last update, and it isn't ranked by today's priority score."

// Hover-triggered, matching RfwBadge - a passive status flag. Backed by
// the API's `is_stale` field (see backend staleness.py).
export function HistoricalBadge({ compact = false }: { compact?: boolean }) {
  const [hovered, setHovered] = useState(false)
  const ref = useRef<HTMLSpanElement>(null)

  return (
    <span
      ref={ref}
      className="stale-badge"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      {compact ? 'Historical' : "Historical - no longer in NIFC's current feed"}
      {hovered && <TooltipBubble anchorRef={ref} text={HISTORICAL_TOOLTIP_TEXT} />}
    </span>
  )
}
