/**
 * MandapamMark — the stone-slab mark from Valav's sketch (2026-12-16), drawn
 * flat in `currentColor` so it takes the room's colour (Bronze in அகம், Deep
 * Bronze in புறம்).
 *
 *   view="side": the bubble floating over a stepped, pillared lotus base.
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
  // Side view: three slabs, a row of pillars under a beam, the bubble above.
  const pillars = Array.from({ length: 9 }, (_, i) => 26 + i * 8.5)
  return (
    <svg viewBox="0 0 120 120" width={size} height={size} className={className} {...label}>
      <g fill="currentColor">
        <path d={lotusPath(60, 108, 52, 0.12)} />
        <rect x="12" y="99" width="96" height="9" rx="2" />
        <rect x="18" y="91" width="84" height="8" rx="2" opacity="0.85" />
        <rect x="22" y="84" width="76" height="7" rx="2" />
        {pillars.map((x) => (
          <rect key={x} x={x - 2} y="62" width="4" height="22" rx="1" opacity="0.9" />
        ))}
        <rect x="20" y="57" width="80" height="6" rx="2" />
      </g>
      <circle cx="60" cy="32" r="22" fill="none" stroke="currentColor" strokeWidth="4" />
      <circle cx="53" cy="25" r="4" fill="currentColor" opacity="0.5" />
    </svg>
  )
}
