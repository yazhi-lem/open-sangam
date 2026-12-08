/**
 * MuppalVerdict — the முப்பால் harness verdict on one answer: அறம் · பொருள் · இன்பம்.
 *
 * Display layer only: `muppalGates.js` reads the backend's verdict, this
 * renders it. The prop is `muppalSummary()`'s projection of the gates; a
 * thread saved before that projection existed still carries the raw verdict
 * object, so a plain object is read here too. Two rules it must never break:
 *
 *   - a failed gate is visible, never hidden, collapsed, or softened into a
 *     tooltip — the reader has to see that the answer did not pass;
 *   - a gate with no data reads "தெரியவில்லை", never "passed". Silence is not
 *     consent.
 *
 * When the answer carries no verdict at all this renders nothing: an older
 * backend, or an offline fallback, has no gates to show.
 */
import { CircleHelp, CircleX, ShieldCheck } from 'lucide-react'
import LanguageText from '../ui/LanguageText'
import useAppStore from '../../store/useAppStore'
import { UNKNOWN_LABEL, normalizeGates } from './muppalGates.js'

const STATE_STYLE = {
  pass: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400',
  fail: 'border-rose-500/60 bg-rose-500/15 text-rose-700 dark:text-rose-300',
  unknown: 'border-line bg-surface-alt/60 text-muted',
}

const STATE_ICON = { pass: ShieldCheck, fail: CircleX, unknown: CircleHelp }

const COPY = {
  ta: {
    label: 'முப்பால் தேர்வு',
    failedBanner: 'இந்த விடை முப்பால் தேர்வில் தேரவில்லை',
    pass: 'தேர்ந்தது',
    fail: 'தேரவில்லை',
    unknown: UNKNOWN_LABEL.ta,
  },
  en: {
    label: 'Muppal verdict',
    failedBanner: 'This answer did not pass the muppal harness',
    pass: 'pass',
    fail: 'fail',
    unknown: UNKNOWN_LABEL.en,
  },
}

export default function MuppalVerdict({ verdict, className = '' }) {
  const language = useAppStore((s) => s.language)
  const copy = language === 'ta' ? COPY.ta : COPY.en
  // The stored projection is already read; a raw verdict object from an older
  // saved thread is not. Either way the shape is normalised before render:
  // `reasons` and `state` come from localStorage and are not trusted here.
  const gates = normalizeGates(verdict)

  if (!gates) return null

  const failed = gates.filter((gate) => gate.state === 'fail')

  return (
    <section
      aria-label={copy.label}
      className={`space-y-1.5 rounded-xl border px-2.5 py-2 ${
        failed.length > 0
          ? 'border-rose-500/50 bg-rose-500/5'
          : 'border-line/70 bg-surface-alt/30'
      } ${className}`}
    >
      {failed.length > 0 && (
        <p className="flex items-center gap-1.5 text-[11px] font-semibold text-rose-700 dark:text-rose-300">
          <CircleX size={12} aria-hidden="true" />
          {copy.failedBanner}
        </p>
      )}

      <ul className="flex flex-wrap items-center gap-1.5">
        {gates.map((gate) => {
          const Icon = STATE_ICON[gate.state]
          const stateLabel = copy[gate.state]
          return (
            <li
              key={gate.key}
              data-gate={gate.key}
              data-state={gate.state}
              // The score exists only in the tooltip otherwise, so a touch
              // reader or a screen reader never hears it. Put it in the
              // accessible name too; the visible text stays unchanged.
              title={gate.score === null ? stateLabel : `${stateLabel} · ${Math.round(gate.score * 100)}%`}
              aria-label={
                gate.score === null
                  ? `${gate.ta} · ${stateLabel}`
                  : `${gate.ta} · ${stateLabel} · ${Math.round(gate.score * 100)}%`
              }
              className={`inline-flex items-center gap-1 rounded-full border px-1.5 py-0.5 text-[10px] font-semibold ${STATE_STYLE[gate.state]}`}
            >
              <Icon size={10} aria-hidden="true" />
              <span lang="ta" className="tamil">
                {gate.ta}
              </span>
              <span className="font-normal opacity-80">· {stateLabel}</span>
            </li>
          )
        })}
        <li className="text-[9px] font-normal text-faint">
          <LanguageText ta={COPY.ta.label} en={COPY.en.label} />
        </li>
      </ul>

      {/* Reasons are the gate's own Tamil. Shown for a failed gate, always —
          never behind a toggle, never truncated to a count. */}
      {failed.some((gate) => gate.reasons.length > 0) && (
        <ul className="space-y-0.5">
          {failed.map((gate) =>
            gate.reasons.map((reason) => (
              <li key={`${gate.key}:${reason}`} className="text-[10px] leading-snug text-rose-700/90 dark:text-rose-300/90">
                <span lang="ta" className="tamil font-semibold">
                  {gate.ta}:
                </span>{' '}
                <span lang="ta" className="tamil">
                  {reason}
                </span>
              </li>
            )),
          )}
        </ul>
      )}
    </section>
  )
}
