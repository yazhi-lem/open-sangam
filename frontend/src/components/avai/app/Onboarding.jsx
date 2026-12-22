/**
 * Onboarding — the three-step welcome to the அவை, shown on the first visit
 * and again from "வழிகாட்டியை மீண்டும் காண்". The final step ends on a single
 * carved-granite Avai CTA button that brings the reader straight into the 3D
 * அவை மண்டபம் (/avai/mandapam).
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { ArrowRight, BookMarked, MessageCircle, Users } from 'lucide-react'
import { COPY, COUNCIL, COUNCIL_IDS } from '../../../data/avaiCouncil'
import { useAvaiMode } from '../../../hooks/useAvaiMode'
import { useDialogFocus } from '../../../hooks/useDialogFocus'
import { AvaiMark, Emblem } from './parts'

const T = COPY.onboarding
const AVAI_WORLD_PATH = '/avai/mandapam'
const AVAI_LOGO_BRONZE = '/brand/avai/avai-mark-bronze.svg'

const PATHS = [
  { id: 'ask', Icon: MessageCircle },
  { id: 'discuss', Icon: Users },
  { id: 'records', Icon: BookMarked },
]

export default function Onboarding({ onDone }) {
  const { mode } = useAvaiMode()
  const [step, setStep] = useState(0)
  const headingRef = useRef(null)
  const dialogRef = useRef(null)
  const enterWorld = useCallback(() => onDone(AVAI_WORLD_PATH), [onDone])
  useDialogFocus(dialogRef, enterWorld)
  const total = T.steps.length
  const isLast = step === total - 1
  const current = T.steps[step]

  useEffect(() => {
    headingRef.current?.focus()
  }, [step])

  return (
    <div className="av-overlay">
      <div ref={dialogRef} className="av-sheet" role="dialog" aria-modal="true" aria-labelledby="av-onboard-title" lang="ta">
        <AvaiMark className="av-sheet-mark" width={60} />
        <p className="av-small" style={{ textAlign: 'center', margin: 0 }}>
          {T.stepOf(step + 1, total)}
        </p>
        <h2
          id="av-onboard-title"
          ref={headingRef}
          tabIndex={-1}
          className="av-h1"
          style={{ textAlign: 'center', marginTop: '0.3rem' }}
        >
          {current.title}
        </h2>
        <p className="av-lead" style={{ textAlign: 'center' }}>
          {current.body}
        </p>

        {step === 1 && (
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {COUNCIL_IDS.map((id) => (
              <li key={id} className="av-choice" style={{ cursor: 'default' }}>
                <Emblem id={id} />
                <span>
                  <span className="av-choice-title">{COUNCIL[id].name}</span>
                  <span className="av-choice-body">{COUNCIL[id].role}</span>
                </span>
              </li>
            ))}
          </ul>
        )}

        {step === 2 && (
          <>
            <ul style={{ listStyle: 'none', padding: 0, margin: '0 0 1rem' }}>
              {PATHS.map(({ id, Icon }) => (
                <li key={id} className="av-choice" style={{ cursor: 'default' }}>
                  <span className="av-choice-icon">
                    <Icon size={18} aria-hidden="true" />
                  </span>
                  <span>
                    <span className="av-choice-title">{T.paths[id].title}</span>
                    <span className="av-choice-body">{T.paths[id].body}</span>
                  </span>
                </li>
              ))}
            </ul>

            <button
              type="button"
              className="av-granite-cta"
              data-mode={mode}
              onClick={enterWorld}
            >
              <span className="av-granite-cta-seal" aria-hidden="true">
                <img src={AVAI_LOGO_BRONZE} alt="" width="24" height="27" draggable="false" />
              </span>
              <span className="av-granite-cta-text">
                <span className="av-granite-cta-title">{COPY.appShort}</span>
                <span className="av-granite-cta-sub">{COPY.mandapam.enter}</span>
              </span>
              <ArrowRight size={20} className="av-granite-cta-arrow" aria-hidden="true" />
            </button>
          </>
        )}

        <div className="av-dots" aria-hidden="true">
          {T.steps.map((s, i) => (
            <span key={s.title} data-on={i === step ? 'true' : 'false'} />
          ))}
        </div>

        <div className="av-row" style={{ justifyContent: isLast ? 'center' : 'space-between' }}>
          {step > 0 ? (
            <button type="button" className="av-btn" data-variant="ghost" onClick={() => setStep(step - 1)}>
              {T.back}
            </button>
          ) : (
            <button type="button" className="av-btn" data-variant="ghost" onClick={enterWorld}>
              {T.skip}
            </button>
          )}
          {!isLast && (
            <button type="button" className="av-btn" onClick={() => setStep(step + 1)}>
              {T.next}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
