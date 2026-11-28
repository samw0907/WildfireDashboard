import { useRef, useState } from 'react'
import { TooltipBubble } from './TooltipBubble'

const STALE_TOOLTIP_TEXT =
  'No NIFC update for 28+ days - likely out or no longer reported. Kept as historical data; exposure figures are frozen at their last update.'

// Hover-triggered, matching RfwBadge - a passive status flag.
export function StaleBadge({ compact = false }: { compact?: boolean }) {
  const [hovered, setHovered] = useState(false)
  const ref = useRef<HTMLSpanElement>(null)

  return (
    <span
      ref={ref}
      className="stale-badge"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      {compact ? 'Stale' : 'Stale - no NIFC update in 28+ days'}
      {hovered && <TooltipBubble anchorRef={ref} text={STALE_TOOLTIP_TEXT} />}
    </span>
  )
}
