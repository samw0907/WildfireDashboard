import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { listFires, type Fire } from '../api'
import { FireMap } from '../components/FireMap'
import { useShowHistorical, visibleInOverview } from '../useShowHistorical'

export function MapPage() {
  const [fires, setFires] = useState<Fire[]>([])
  const navigate = useNavigate()
  const { showHistorical, setShowHistorical } = useShowHistorical()
  const visibleFires = fires.filter((f) => visibleInOverview(f, showHistorical))
  const historicalCount = fires.filter((f) => f.is_stale && !f.has_acquisition).length

  useEffect(() => {
    listFires()
      .then(setFires)
      .catch(() => setFires([]))
  }, [])

  return (
    <div className="map-page">
      <FireMap
        fires={visibleFires}
        onSelectFire={(id) => navigate(`/fires/${id}`)}
        enableAlerts
        historicalToggle={{ show: showHistorical, onChange: setShowHistorical, count: historicalCount }}
      />
    </div>
  )
}
