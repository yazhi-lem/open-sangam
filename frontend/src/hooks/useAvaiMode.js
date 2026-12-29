import useAppStore from '../store/useAppStore'

/**
 * The அவை's room — அகம் or புறம் — read from and written to the store.
 *
 * The room is its own state: it picks the mandapam's camera and the chat's
 * opening topics. It is deliberately *not* the site theme (`sangam:theme`),
 * so choosing புறம் no longer repaints the page light.
 *
 * `modeSeq` counts room presses, the one already chosen included: a caller that
 * has its own camera state keys it by the sequence, so pressing புறம் always
 * brings the mandapam back rather than being a no-op.
 */
export function useAvaiMode() {
  const mode = useAppStore((s) => s.avaiMode)
  const modeSeq = useAppStore((s) => s.avaiModeSeq)
  const setMode = useAppStore((s) => s.setAvaiMode)
  return { mode, modeSeq, setMode }
}
