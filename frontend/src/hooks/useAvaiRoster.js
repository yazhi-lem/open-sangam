/**
 * useAvaiRoster — the poet roster, read from the backend's capabilities probe.
 *
 * The hook never invents a poet list: while the probe is in flight the roster
 * is empty (`status: 'loading'`), and when it fails the roster is the display
 * extras only, marked `offline-fallback` so the UI can say it is display-only.
 */
import { useEffect, useState } from 'react'
import { OFFLINE_FALLBACK, fetchCapabilities } from '../services/avaiService'
import { buildOfflineRoster, buildRoster } from '../data/pulavarRoster'

const INITIAL = {
  status: 'loading',
  source: 'loading',
  capabilities: null,
  poets: [],
}

export default function useAvaiRoster() {
  const [roster, setRoster] = useState(INITIAL)

  useEffect(() => {
    let cancelled = false

    fetchCapabilities().then(({ capabilities, isLive, source }) => {
      if (cancelled) return
      if (isLive && capabilities?.poets?.length) {
        setRoster({
          status: 'live',
          source,
          capabilities,
          poets: buildRoster(capabilities),
        })
        return
      }
      setRoster({
        status: 'offline',
        source: OFFLINE_FALLBACK,
        capabilities: null,
        poets: buildOfflineRoster(),
      })
    })

    return () => {
      cancelled = true
    }
  }, [])

  return roster
}
