import { diveToRoom } from '../components/avai/app/roomDive'
import { modeForTheme, themeForMode } from '../data/avaiMode'
import { useTheme } from './useTheme'

/** The அவை's room — அகம் or புறம் — read from and written to the site theme. */
export function useAvaiMode() {
  const { theme, setTheme } = useTheme()
  const mode = modeForTheme(theme)
  const setMode = (next) => {
    if (next !== mode) diveToRoom(next, () => setTheme(themeForMode(next)))
  }
  return { mode, setMode }
}
