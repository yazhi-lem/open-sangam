/**
 * useAvaiRoster — the poet roster, read from the backend's capabilities probe.
 *
 * The hook never invents a roster: while the probe is in flight it is `[]`
 * (`loading`); when the probe fails it is the display extras, marked
 * `offline-fallback`; when the backend answers but serves no poets it is
 * `empty` — a reachable service is not "offline", and saying so would be a lie
 * the user cannot check.
 *
 * It also subscribes to the probe, so one transient failure does not pin the
 * page to the display-only roster: a later successful probe (the ask path
 * re-probes after the first answer that succeeds) updates every surface.
 */
import { useEffect, useState } from 'react'
import {
  OFFLINE_FALLBACK,
  fetchCapabilities,
  subscribeCapabilities,
} from '../services/avaiService.js'
import { buildOfflineRoster, buildRoster } from '../data/pulavarRoster.js'

const INITIAL = {
  status: 'loading',
  source: 'loading',
  capabilities: null,
  poets: [],
}

/** One resolved probe → the state this hook exposes. */
export function rosterFromProbe({ capabilities, isLive, source } = {}) {
  const poets = isLive ? buildRoster(capabilities) : []

  if (isLive && poets.length > 0) {
    return { status: 'live', source, capabilities, poets }
  }
  if (isLive) {
    // Reachable, but the backend serves no poets. Not an error we can hide.
    return { status: 'empty', source, capabilities, poets: [] }
  }
  return {
    status: 'offline',
    source: OFFLINE_FALLBACK,
    capabilities: null,
    poets: buildOfflineRoster(),
  }
}

export default function useAvaiRoster() {
  const [roster, setRoster] = useState(INITIAL)

  useEffect(() => {
    let cancelled = false

    const apply = (probe) => {
      if (!cancelled) setRoster(rosterFromProbe(probe))
    }

    const unsubscribe = subscribeCapabilities(apply)
    fetchCapabilities().then(apply)

    return () => {
      cancelled = true
      unsubscribe()
    }
  }, [])

  return roster
}
