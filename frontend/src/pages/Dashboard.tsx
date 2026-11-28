import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { listFires, exposureAtBand, type Fire } from '../api'
import { StatCard } from '../components/StatCard'
import { ImpactStatCard } from '../components/ImpactStatCard'
import { PageLoading } from '../components/PageLoading'
import { FireMap } from '../components/FireMap'
import { FireFilters, EMPTY_FILTERS, applyFilters, type FiltersState } from '../components/FireFilters'
import { FireTable } from '../components/FireTable'
import { useShowHistorical, visibleInOverview } from '../useShowHistorical'
import { FlameIcon, AreaIcon, BuildingIcon, PeopleIcon, WarningIcon } from '../components/icons'

function sumBand(fires: Fire[], band: number, field: 'building_count' | 'population_est'): number {
  return fires.reduce((sum, f) => sum + (exposureAtBand(f.exposure, band)?.[field] ?? 0), 0)
}

export function Dashboard() {
  const [fires, setFires] = useState<Fire[] | null>(null)
  const [error, setError] = useState(false)
  const [filters, setFilters] = useState<FiltersState>(EMPTY_FILTERS)
  const { showHistorical, setShowHistorical } = useShowHistorical()
  const navigate = useNavigate()

  useEffect(() => {
    listFires()
      .then(setFires)
      .catch(() => setError(true))
  }, [])

  // Overview set: live fires, plus SAR-assessed historical fires always,
  // plus every other historical fire only when the toggle is on. The map
  // and table both draw from this; headline totals use live fires only.
  const overviewFires = useMemo(
    () => (fires ?? []).filter((f) => visibleInOverview(f, showHistorical)),
    [fires, showHistorical],
  )
  const togglableHistoricalCount = (fires ?? []).filter((f) => f.is_stale && !f.has_acquisition).length
  const historicalToggle = {
    show: showHistorical,
    onChange: setShowHistorical,
    count: togglableHistoricalCount,
  }
  const filteredFires = useMemo(() => applyFilters(overviewFires, filters), [overviewFires, filters])

  if (error) {
    return (
      <div className="page-error">
        Could not load fire data. The backend may be temporarily unavailable — try again shortly.
      </div>
    )
  }

  // Headline stats describe the current situation, so they count live
  // fires only, whatever the historical toggle says - historical fires
  // (incl. SAR-assessed ones) are never summed into "active" totals.
  const liveFires = fires ? fires.filter((f) => !f.is_stale) : []
  const staleCount = fires ? fires.length - liveFires.length : 0
  const totalAcres = liveFires.reduce((sum, f) => sum + (f.acres ?? 0), 0)
  const buildingsImpacted = sumBand(liveFires, 0, 'building_count')
  const buildingsUnderThreat = sumBand(liveFires, 2400, 'building_count')
  const populationImpacted = sumBand(liveFires, 0, 'population_est')
  const populationUnderThreat = sumBand(liveFires, 2400, 'population_est')
  const firesWithPopulation = liveFires.filter((f) => exposureAtBand(f.exposure, 2400)?.population_est != null).length
  const firesInActiveWarning = liveFires.filter((f) => f.in_active_fire_weather_warning).length

  return (
    <div className="dashboard">
      <h1>Dashboard</h1>
      <p className="page-subtitle">Current US wildfire perimeters, sourced from NIFC WFIGS</p>

      {fires && (
        <>
          <div className="stat-row">
            <StatCard label="Active fires tracked" value={liveFires.length} icon={FlameIcon} />
            <StatCard
              label="Total acres"
              value={Math.round(totalAcres).toLocaleString()}
              accent="orange"
              icon={AreaIcon}
            />
            <StatCard
              label="Under Red Flag Warning"
              value={firesInActiveWarning}
              accent="red"
              icon={WarningIcon}
            />
            <ImpactStatCard
              label="Buildings"
              icon={BuildingIcon}
              accent="red"
              impacted={buildingsImpacted.toLocaleString()}
              underThreat={buildingsUnderThreat.toLocaleString()}
            />
            <ImpactStatCard
              label="Population"
              icon={PeopleIcon}
              accent="red"
              impacted={Math.round(populationImpacted).toLocaleString()}
              underThreat={Math.round(populationUnderThreat).toLocaleString()}
            />
          </div>
          {firesWithPopulation < liveFires.length && (
            <p className="exposure-note">
              Population totals still filling in ({firesWithPopulation} of {liveFires.length} fires processed).
            </p>
          )}
          {staleCount > 0 && (
            <p className="exposure-note">
              Totals above count live fires only. {staleCount} historical fire{staleCount === 1 ? '' : 's'} (no
              longer in NIFC&apos;s current feed) are kept as reference data - SAR-assessed ones are always listed
              below, the rest via &ldquo;Show historical fires&rdquo;.
            </p>
          )}
        </>
      )}

      <div className="dashboard-map-full">
        {/* Mounted immediately regardless of whether `fires` has loaded yet
            (matches MapPage) - the map's own alerts fetch is independent of
            fire-perimeter data, so it shouldn't be needlessly delayed behind
            the (sometimes slow) fires list just because this page also shows
            a table below that genuinely does need it. Previously this whole
            page - map included - waited behind a single `if (!fires) return
            <PageLoading />`, which is exactly why Red Flag Warnings loaded
            immediately on the standalone Map page but lagged/appeared "not
            working" here. */}
        <FireMap
          fires={overviewFires}
          onSelectFire={(id) => navigate(`/fires/${id}`)}
          enableAlerts
          historicalToggle={historicalToggle}
        />
      </div>

      {fires ? (
        <>
          <FireFilters
            fires={overviewFires}
            filters={filters}
            onChange={setFilters}
            showHistorical={showHistorical}
            onShowHistoricalChange={setShowHistorical}
            historicalCount={togglableHistoricalCount}
          />
          <p className="filter-result-count">
            Showing {filteredFires.length} of {overviewFires.length} fires
          </p>
          <FireTable fires={filteredFires} onSelectFire={(id) => navigate(`/fires/${id}`)} />
        </>
      ) : (
        <PageLoading label="Loading fires…" />
      )}
    </div>
  )
}
