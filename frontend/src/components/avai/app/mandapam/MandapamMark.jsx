/**
 * MandapamMark — the stone-slab mark from Valav's sketch (2026-12-16), drawn
 * flat in `currentColor` so it takes the room's colour (Bronze in அகம், Deep
 * Bronze in புறம்).
 *
 *   view="side": the Bubble dome on its lotus crown over a pillared, stepped base.
 *   view="top":  the lotus outline with the central circle.
 *
 * A design proposal beside the brand kit's AVAI mark, not a replacement: it is
 * the flat stand-in for the 3D mandapam when WebGL is unavailable.
 */
import { lotusOutline } from './mandapamPlan'

function lotusPath(cx, cy, radius, squashY = 1) {
  const pts = lotusOutline(radius, 96)
  return `${pts.map(([x, z], i) => `${i ? 'L' : 'M'}${(cx + x).toFixed(2)} ${(cy + z * squashY).toFixed(2)}`).join(' ')}Z`
}

export default function MandapamMark({ view = 'side', size = 120, title = '', className = '' }) {
  const label = title ? { role: 'img', 'aria-label': title } : { 'aria-hidden': 'true' }
  if (view === 'top') {
    return (
      <svg viewBox="0 0 120 120" width={size} height={size} className={className} {...label}>
        <path d={lotusPath(60, 60, 54)} fill="none" stroke="currentColor" strokeWidth="4" strokeLinejoin="round" />
        <circle cx="60" cy="60" r="20" fill="none" stroke="currentColor" strokeWidth="4" />
      </svg>
    )
  }
  // Side view: circular steps, a row of turned pillars under the canopy, the
  // lotus crown, and the Bubble dome seated in it.
  const pillars = Array.from({ length: 11 }, (_, i) => 19 + i * 8.2)
  const petals = Array.from({ length: 7 }, (_, i) => 36 + i * 8)
  return (
    <svg viewBox="0 0 120 120" width={size} height={size} className={className} {...label}>
      <g fill="currentColor">
        <rect x="6" y="104" width="108" height="7" rx="2" />
        <rect x="11" y="98" width="98" height="6" rx="2" opacity="0.85" />
        <rect x="15" y="92" width="90" height="6" rx="2" />
        {pillars.map((x) => (
          <rect key={x} x={x - 1.6} y="66" width="3.2" height="26" rx="1" opacity="0.9" />
        ))}
        <rect x="10" y="60" width="100" height="6" rx="2" />
        {petals.map((x) => (
          <path key={x} d={`M${x} 60 Q${x + 4} 50 ${x + 8} 60 Z`} opacity="0.85" />
        ))}
      </g>
      <path d="M38 58 A22 22 0 0 1 82 58" fill="none" stroke="currentColor" strokeWidth="3.5" />
      <circle cx="52" cy="44" r="3" fill="currentColor" opacity="0.5" />
    </svg>
  )
}
