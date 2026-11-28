import { useEffect, useState } from 'react'
import type { Fire } from './api'

const STORAGE_KEY = 'wildfiredashboard-show-historical'

// Whether overview views (Dashboard table + map, Map page) include
// historical fires - default off, remembered across visits/pages like the
// theme and sidebar settings. Fire Detail pages ignore it: a historical
// fire is always reachable directly.
export function useShowHistorical() {
  const [showHistorical, setShowHistorical] = useState<boolean>(() => localStorage.getItem(STORAGE_KEY) === 'true')

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, String(showHistorical))
  }, [showHistorical])

  return { showHistorical, setShowHistorical }
}

// SAR-assessed historical fires stay visible even with the toggle off -
// they're the project's core showcase, and hiding them by default would
// hide the work itself. Still greyed on the map and excluded from totals.
export function visibleInOverview(fire: Fire, showHistorical: boolean): boolean {
  return !fire.is_stale || showHistorical || fire.has_acquisition
}
